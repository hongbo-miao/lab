package utils

import (
	"context"
	"encoding/json"
	"errors"
	"net"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestConfigureOPALClientSendsConfigAndToken(t *testing.T) {
	var path, authorization string
	var got OPALClientConfig
	server := httptest.NewServer(http.HandlerFunc(func(_ http.ResponseWriter, r *http.Request) {
		path = r.URL.Path
		authorization = r.Header.Get("Authorization")
		if err := json.NewDecoder(r.Body).Decode(&got); err != nil {
			t.Error(err)
		}
	}))
	defer server.Close()
	host, port, err := net.SplitHostPort(server.Listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	t.Setenv("OPAL_SERVER_HOST", host)
	t.Setenv("OPAL_SERVER_PORT", port)
	t.Setenv("OPAL_CLIENT_TOKEN", "test-token")

	_, err = ConfigureOPALClient(context.Background(), &OPALClientConfig{Entries: []Entry{{DstPath: "/roles"}}})
	if err != nil {
		t.Fatal(err)
	}
	if path != "/data/config" || authorization != "Bearer test-token" {
		t.Errorf("got path %q and authorization %q", path, authorization)
	}
	if len(got.Entries) != 1 || got.Entries[0].DstPath != "/roles" {
		t.Errorf("got config %+v", got)
	}
}

func TestConfigureOPALClientReturnsErrorWhenRejected(t *testing.T) {
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusUnauthorized)
	}))
	defer server.Close()
	host, port, err := net.SplitHostPort(server.Listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	t.Setenv("OPAL_SERVER_HOST", host)
	t.Setenv("OPAL_SERVER_PORT", port)

	if _, err := ConfigureOPALClient(context.Background(), &OPALClientConfig{}); err == nil {
		t.Error("got nil, want an error for a rejected config")
	}
}

func TestConfigureOPALClientStopsAtDeadline(t *testing.T) {
	release := make(chan struct{})
	server := httptest.NewServer(http.HandlerFunc(func(http.ResponseWriter, *http.Request) { <-release }))
	defer server.Close()
	defer close(release)
	host, port, err := net.SplitHostPort(server.Listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	t.Setenv("OPAL_SERVER_HOST", host)
	t.Setenv("OPAL_SERVER_PORT", port)
	ctx, cancel := context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancel()

	if _, err := ConfigureOPALClient(ctx, &OPALClientConfig{}); !errors.Is(err, context.DeadlineExceeded) {
		t.Errorf("got error %v, want %v", err, context.DeadlineExceeded)
	}
}
