package routes

import (
	"context"
	"net"
	"net/http"
	"net/http/httptest"
	"strconv"
	"strings"
	"sync/atomic"
	"testing"

	"github.com/dgraph-io/dgo/v250"
	"github.com/dgraph-io/dgo/v250/protos/api"
	"github.com/gin-gonic/gin"
	"github.com/go-resty/resty/v2"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/resolvers"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/utils"
	greet "github.com/hongbo-miao/lab/api/api-go/graphql-server/proto/greet/v1"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
	"github.com/valkey-io/valkey-go/mock"
	"go.uber.org/mock/gomock"
	"google.golang.org/grpc"
)

const jwtSecret = "test-secret"

type dgraphServer struct {
	api.UnimplementedDgraphServer
}

func (*dgraphServer) Query(_ context.Context, req *api.Request) (*api.Response, error) {
	json := `{"me": [{"name": "Rose", "age": 20, "email": "rose@example.com", "roles": ["customer"]}]}`
	if strings.Contains(req.Query, "checkpwd") {
		json = `{"verifyPassword": [{"checkpwd(password)": ` + strconv.FormatBool(req.Vars["$password"] == "correct") + `}]}`
	} else if strings.Contains(req.Query, "user(func") {
		json = `{"user": [{"uid": "0x1", "name": "Rose"}]}`
	}
	return &api.Response{Json: []byte(json)}, nil
}

type greetServer struct{}

func (*greetServer) Greet(_ context.Context, req *greet.GreetRequest) (*greet.GreetResponse, error) {
	return &greet.GreetResponse{Result: "Hello " + req.GetFirstName()}, nil
}

type countingListener struct {
	net.Listener
	connectionCount atomic.Int32
}

func (l *countingListener) Accept() (net.Conn, error) {
	conn, err := l.Listener.Accept()
	if err == nil {
		l.connectionCount.Add(1)
	}
	return conn, err
}

func setupTestRouter(t *testing.T) (*gin.Engine, *countingListener) {
	t.Helper()
	tcpListener, err := net.Listen("tcp", "127.0.0.1:0")
	require.NoError(t, err)
	listener := &countingListener{Listener: tcpListener}
	server := grpc.NewServer()
	api.RegisterDgraphServer(server, &dgraphServer{})
	greet.RegisterGreetServiceServer(server, &greetServer{})
	go func() { _ = server.Serve(listener) }()
	t.Cleanup(server.Stop)

	host, port, err := net.SplitHostPort(listener.Addr().String())
	require.NoError(t, err)
	conn, err := utils.NewGRPCConnection(host, port)
	require.NoError(t, err)
	t.Cleanup(func() { _ = conn.Close() })

	opaServer := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		_, _ = w.Write([]byte(`{"result": true}`))
	}))
	t.Cleanup(opaServer.Close)

	opaQuery, err := utils.NewOPAQuery(context.Background())
	require.NoError(t, err)

	r := SetupRouter("development", mock.NewClient(gomock.NewController(t)), nil, &resolvers.Resolver{
		JWTSecret: jwtSecret,
		//nolint:staticcheck // Same client as in main.go
		DgraphClient: dgo.NewDgraphClient(api.NewDgraphClient(conn)),
		GreetClient:  greet.NewGreetServiceClient(conn),
		OPAClient:    resty.New().SetBaseURL(opaServer.URL),
		OPAQuery:     opaQuery,
	})
	return r, listener
}

func postGraphQL(t *testing.T, r *gin.Engine, token string, query string) string {
	t.Helper()
	w := httptest.NewRecorder()
	req := httptest.NewRequest(http.MethodPost, "/graphql", strings.NewReader(`{"query": "`+strings.ReplaceAll(query, `"`, `\"`)+`"}`))
	req.Header.Set("Content-Type", "application/json")
	if token != "" {
		req.Header.Set("Authorization", "Bearer "+token)
	}
	r.ServeHTTP(w, req)
	assert.Equal(t, http.StatusOK, w.Code)
	return w.Body.String()
}

func TestHealthRoute(t *testing.T) {
	r, _ := setupTestRouter(t)

	w := httptest.NewRecorder()
	r.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/", nil))

	assert.Equal(t, http.StatusOK, w.Code)
	assert.Equal(t, "{\"status\":\"ok\"}", w.Body.String())
}

func TestGraphQLRouteWithoutToken(t *testing.T) {
	r, _ := setupTestRouter(t)
	assert.JSONEq(t, `{
		"data": {"seed": {"seedNumber": 42}, "me": null},
		"errors": [{"locations": [{"line": 1, "column": 23}], "message": "no myID", "path": ["me"]}]
	}`, postGraphQL(t, r, "", `{ seed { seedNumber } me { name } }`))
}

func TestGraphQLRouteWithToken(t *testing.T) {
	token, err := utils.GenerateJWTToken(jwtSecret, "0x1")
	require.NoError(t, err)

	tests := map[string]struct{ query, want string }{
		"me":          {`{ me { id name age roles } }`, `{"me": {"id": "0x1", "name": "Rose", "age": 20, "roles": ["customer"]}}`},
		"user":        {`{ user(id: "0x1") { name } }`, `{"user": {"name": "Rose"}}`},
		"greeting":    {`{ greeting(firstName: "Rose", lastName: "Lee") { content } }`, `{"greeting": {"content": "Hello Rose"}}`},
		"opa allowed": {`{ opa(action: "read", resource: "dog") { decision } }`, `{"opa": {"decision": true}}`},
		"opa denied":  {`{ opa(action: "delete", resource: "dog") { decision } }`, `{"opa": {"decision": false}}`},
		"opal":        {`{ opal(action: "read", resource: "dog") { decision } }`, `{"opal": {"decision": true}}`},
		"dog":         {`{ dog(id: "1") { name } }`, `{"dog": {"name": "Bella"}}`},
	}
	r, listener := setupTestRouter(t)
	for name, tt := range tests {
		t.Run(name, func(t *testing.T) {
			assert.JSONEq(t, `{"data": `+tt.want+`}`, postGraphQL(t, r, token, tt.query))
		})
	}
	assert.Equal(t, int32(1), listener.connectionCount.Load())
}

func TestSignIn(t *testing.T) {
	r, _ := setupTestRouter(t)
	assert.Contains(t, postGraphQL(t, r, "", `mutation { signIn(email: "rose@example.com", password: "correct") { jwtToken } }`), `"jwtToken":"ey`)
	assert.Contains(t, postGraphQL(t, r, "", `mutation { signIn(email: "rose@example.com", password: "wrong") { jwtToken } }`), "not valid password")
}
