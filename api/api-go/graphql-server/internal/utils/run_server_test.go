package utils

import (
	"context"
	"net"
	"net/http"
	"testing"
)

func TestRunServerFinishesRunningRequest(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	server := &http.Server{}
	shutdownStarted := make(chan struct{})
	server.RegisterOnShutdown(func() { close(shutdownStarted) })
	server.Handler = http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
		cancel()
		<-shutdownStarted
		w.WriteHeader(http.StatusNoContent)
	})
	runErr := make(chan error, 1)
	go func() { runErr <- RunServer(ctx, server, func() error { return server.Serve(listener) }) }()

	res, err := http.Get("http://" + listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = res.Body.Close() }()
	if res.StatusCode != http.StatusNoContent {
		t.Errorf("got status %d, want %d", res.StatusCode, http.StatusNoContent)
	}
	if err := <-runErr; err != nil {
		t.Errorf("got error %v, want nil", err)
	}
}

func TestRunServerReturnsServeError(t *testing.T) {
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = listener.Close() }()

	server := &http.Server{Addr: listener.Addr().String()}
	if err := RunServer(context.Background(), server, server.ListenAndServe); err == nil {
		t.Error("got nil, want an error for a port in use")
	}
}
