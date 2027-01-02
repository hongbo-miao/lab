package controllers

import (
	"bytes"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
	"github.com/rs/zerolog"
	"github.com/rs/zerolog/log"
)

func TestOPADBCDCRejectsInvalidBody(t *testing.T) {
	gin.SetMode(gin.TestMode)
	r := gin.New()
	// A nil pool panics if a rejected request reaches the database
	r.POST("/opa-db-cdc", OPADBCDC(nil))

	for name, body := range map[string]string{
		"empty":             "",
		"missing client ID": `{"after": {}}`,
	} {
		t.Run(name, func(t *testing.T) {
			w := httptest.NewRecorder()
			r.ServeHTTP(w, httptest.NewRequest(http.MethodPost, "/opa-db-cdc", strings.NewReader(body)))
			if w.Code != http.StatusInternalServerError {
				t.Errorf("got status %d, want %d", w.Code, http.StatusInternalServerError)
			}
		})
	}
}

func TestOPADBCDCKeepsBodyOutOfLogs(t *testing.T) {
	var logs bytes.Buffer
	originalLogger := log.Logger
	log.Logger = zerolog.New(&logs)
	defer func() { log.Logger = originalLogger }()
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.POST("/opa-db-cdc", OPADBCDC(nil))

	body := strings.NewReader(`{"after": {"config": "secret"}}`)
	r.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest(http.MethodPost, "/opa-db-cdc", body))
	if logs.Len() == 0 || strings.Contains(logs.String(), "secret") {
		t.Errorf("got logs %q, want an error without the body", logs.String())
	}
}
