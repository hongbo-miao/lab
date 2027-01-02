package controllers

import (
	"bytes"
	"crypto/rand"
	"crypto/rsa"
	"crypto/x509"
	"encoding/pem"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"github.com/gin-contrib/logger"
	"github.com/gin-gonic/gin"
	"github.com/golang-jwt/jwt/v5"
)

func signToken(t *testing.T, key *rsa.PrivateKey, claims jwt.MapClaims) string {
	t.Helper()
	token, err := jwt.NewWithClaims(jwt.SigningMethodRS256, claims).SignedString(key)
	if err != nil {
		t.Fatal(err)
	}
	return token
}

func generateKey(t *testing.T) *rsa.PrivateKey {
	t.Helper()
	key, err := rsa.GenerateKey(rand.Reader, 2048)
	if err != nil {
		t.Fatal(err)
	}
	return key
}

func TestConfigRejectsInvalidToken(t *testing.T) {
	key := generateKey(t)
	der, err := x509.MarshalPKIXPublicKey(&key.PublicKey)
	if err != nil {
		t.Fatal(err)
	}
	publicKeyPath := filepath.Join(t.TempDir(), "public.pem")
	publicKey := pem.EncodeToMemory(&pem.Block{Type: "PUBLIC KEY", Bytes: der})
	if err := os.WriteFile(publicKeyPath, publicKey, 0o600); err != nil {
		t.Fatal(err)
	}
	t.Setenv("OPAL_AUTH_PUBLIC_KEY_PATH", publicKeyPath)

	tests := map[string]string{
		"missing token": "",
		"wrong key":     signToken(t, generateKey(t), jwt.MapClaims{"opal_client_id": "1"}),
		"expired": signToken(t, key, jwt.MapClaims{
			"opal_client_id": "1",
			"exp":            time.Now().Add(-time.Hour).Unix(),
		}),
		"missing client ID": signToken(t, key, jwt.MapClaims{}),
	}
	gin.SetMode(gin.TestMode)
	r := gin.New()
	r.Use(HideToken)
	// A nil pool panics if a rejected request reaches the database
	r.GET("/config", Config(nil))
	for name, token := range tests {
		t.Run(name, func(t *testing.T) {
			w := httptest.NewRecorder()
			req := httptest.NewRequest(http.MethodGet, "/config?token="+url.QueryEscape(token), nil)
			r.ServeHTTP(w, req)
			if w.Code != http.StatusUnauthorized {
				t.Errorf("got status %d, want %d", w.Code, http.StatusUnauthorized)
			}
		})
	}
}

func TestHideTokenKeepsTokenOutOfLogs(t *testing.T) {
	gin.SetMode(gin.TestMode)
	var logs bytes.Buffer
	var token string
	r := gin.New()
	r.Use(HideToken, logger.SetLogger(logger.WithWriter(&logs)))
	r.GET("/config", func(c *gin.Context) { token = c.GetString(tokenKey) })

	r.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest(http.MethodGet, "/config?token=secret&page=1", nil))
	if token != "secret" {
		t.Errorf("got token %q, want %q", token, "secret")
	}
	if !strings.Contains(logs.String(), "/config?page=1") || strings.Contains(logs.String(), "secret") {
		t.Errorf("got logs %q, want the path without the token", logs.String())
	}
}
