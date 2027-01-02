package utils

import (
	"context"
	"net/http"
	"time"
)

const shutdownTimeout = 10 * time.Second

// RunServer serves until ctx is done, then lets running requests finish.
func RunServer(ctx context.Context, server *http.Server, serve func() error) error {
	serveErr := make(chan error, 1)
	go func() { serveErr <- serve() }()

	select {
	case err := <-serveErr:
		return err
	case <-ctx.Done():
	}

	shutdownCtx, cancel := context.WithTimeout(context.Background(), shutdownTimeout)
	defer cancel()
	return server.Shutdown(shutdownCtx)
}
