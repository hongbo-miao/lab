package controllers

import (
	"bytes"
	"context"
	"io"
	"mime/multipart"
	"net/http"
	"net/http/httptest"
	"testing"

	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/credentials"
	"github.com/aws/aws-sdk-go-v2/service/s3"
	"github.com/gin-gonic/gin"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func postUpload(t *testing.T, ctx context.Context, s3Handler http.HandlerFunc) *httptest.ResponseRecorder {
	t.Helper()
	s3Server := httptest.NewServer(s3Handler)
	t.Cleanup(s3Server.Close)
	s3Client := s3.New(s3.Options{
		BaseEndpoint: aws.String(s3Server.URL),
		Credentials:  credentials.NewStaticCredentialsProvider("test", "test", ""),
		Region:       "us-central1",
		UsePathStyle: true,
	})

	var body bytes.Buffer
	form := multipart.NewWriter(&body)
	part, err := form.CreateFormFile("file", "hello.txt")
	require.NoError(t, err)
	_, err = part.Write([]byte("hello"))
	require.NoError(t, err)
	require.NoError(t, form.Close())

	r := gin.New()
	r.POST("/upload", Upload(s3Client))
	req := httptest.NewRequestWithContext(ctx, http.MethodPost, "/upload", &body)
	req.Header.Set("Content-Type", form.FormDataContentType())
	w := httptest.NewRecorder()
	r.ServeHTTP(w, req)
	return w
}

func TestUpload(t *testing.T) {
	var requests []string
	var uploaded string
	w := postUpload(t, context.Background(), func(w http.ResponseWriter, req *http.Request) {
		requests = append(requests, req.Method+" "+req.URL.Path)
		body, _ := io.ReadAll(req.Body)
		uploaded = string(body)
		w.Header().Set("ETag", "test-etag")
	})

	assert.Equal(t, http.StatusOK, w.Code)
	assert.JSONEq(t, `{"bucket": "production-hm-uploads", "key": "hello.txt", "etag": "test-etag", "versionID": ""}`, w.Body.String())
	assert.Equal(t, []string{"PUT /production-hm-uploads/hello.txt"}, requests)
	assert.Contains(t, uploaded, "hello")
}

func TestUploadStopsWhenRequestIsCanceled(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	w := postUpload(t, ctx, func(_ http.ResponseWriter, _ *http.Request) {
		cancel()
	})

	assert.Equal(t, http.StatusInternalServerError, w.Code)
	assert.Contains(t, w.Body.String(), "context canceled")
}
