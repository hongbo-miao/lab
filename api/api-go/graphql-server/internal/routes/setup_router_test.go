package routes

import (
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/utils"
	"github.com/stretchr/testify/assert"
	"github.com/valkey-io/valkey-go/mock"
	"go.uber.org/mock/gomock"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestHealthRoute(t *testing.T) {
	config := utils.GetConfig()
	ctrl := gomock.NewController(t)
	defer ctrl.Finish()
	valkeyClient := mock.NewClient(ctrl)
	r := SetupRouter(config.AppEnv, valkeyClient, nil)

	w := httptest.NewRecorder()
	req, _ := http.NewRequest("GET", "/", nil)
	r.ServeHTTP(w, req)

	assert.Equal(t, 200, w.Code)
	assert.Equal(t, "{\"status\":\"ok\"}", w.Body.String())
}

func TestGraphQLRoute(t *testing.T) {
	config := utils.GetConfig()
	ctrl := gomock.NewController(t)
	defer ctrl.Finish()
	valkeyClient := mock.NewClient(ctrl)
	r := SetupRouter(config.AppEnv, valkeyClient, nil)

	w := httptest.NewRecorder()
	body := `{"query":"{ seed { seedNumber } me { name } }"}`
	req, _ := http.NewRequest("POST", "/graphql", strings.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	r.ServeHTTP(w, req)

	assert.Equal(t, 200, w.Code)
	assert.JSONEq(t, `{
		"data": {"seed": {"seedNumber": 42}, "me": null},
		"errors": [{"locations": [{"line": 1, "column": 23}], "message": "no myID", "path": ["me"]}]
	}`, w.Body.String())
}
