package utils

import (
	"context"
	"net"
	"time"

	"google.golang.org/grpc"
)

const shutdownTimeout = 10 * time.Second

// RunServer serves until ctx is done, then lets running calls finish.
func RunServer(ctx context.Context, server *grpc.Server, listener net.Listener) error {
	go func() {
		<-ctx.Done()
		timer := time.AfterFunc(shutdownTimeout, server.Stop)
		defer timer.Stop()
		server.GracefulStop()
	}()
	return server.Serve(listener)
}
