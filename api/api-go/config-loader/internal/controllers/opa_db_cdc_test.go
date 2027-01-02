package controllers

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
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
