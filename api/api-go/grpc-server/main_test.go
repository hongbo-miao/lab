package main

import (
	"context"
	"net"
	"os"
	"os/exec"
	"strings"
	"testing"

	"github.com/hongbo-miao/lab/api/api-go/grpc-server/internal/utils"
	"github.com/hongbo-miao/lab/api/api-go/grpc-server/proto/greet/v1"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

func startServer(t *testing.T, ctx context.Context, s *grpc.Server) (v1.GreetServiceClient, chan error) {
	t.Helper()
	lis, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	runErr := make(chan error, 1)
	go func() { runErr <- utils.RunServer(ctx, s, lis) }()

	conn, err := grpc.NewClient(lis.Addr().String(), grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = conn.Close() })
	return v1.NewGreetServiceClient(conn), runErr
}

func TestGreet(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	client, _ := startServer(t, ctx, newServer())

	res, err := client.Greet(context.Background(), &v1.GreetRequest{FirstName: "Rose"})
	if err != nil {
		t.Fatal(err)
	}
	if res.GetResult() != "Hello Rose" {
		t.Errorf("got %q, want %q", res.GetResult(), "Hello Rose")
	}
}

type shutdownDuringCallServer struct {
	server
	shutdown func()
}

func (s *shutdownDuringCallServer) Greet(ctx context.Context, req *v1.GreetRequest) (*v1.GreetResponse, error) {
	s.shutdown()
	return s.server.Greet(ctx, req)
}

func TestShutdownFinishesRunningCall(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	s := grpc.NewServer()
	v1.RegisterGreetServiceServer(s, &shutdownDuringCallServer{shutdown: cancel})
	client, runErr := startServer(t, ctx, s)

	if _, err := client.Greet(context.Background(), &v1.GreetRequest{FirstName: "Rose"}); err != nil {
		t.Errorf("got error %v, want the running call to finish", err)
	}
	if err := <-runErr; err != nil {
		t.Errorf("got error %v, want nil", err)
	}
}

func TestMainFailsWhenPortIsInUse(t *testing.T) {
	if os.Getenv("SHOULD_RUN_MAIN") == "true" {
		main()
		return
	}

	lis, err := net.Listen("tcp", ":0")
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = lis.Close() }()
	_, port, err := net.SplitHostPort(lis.Addr().String())
	if err != nil {
		t.Fatal(err)
	}

	cmd := exec.Command(os.Args[0], "-test.run=^TestMainFailsWhenPortIsInUse$")
	cmd.Env = append(os.Environ(), "SHOULD_RUN_MAIN=true", "PORT="+port)
	output, _ := cmd.CombinedOutput()
	if exitCode := cmd.ProcessState.ExitCode(); exitCode != 1 {
		t.Errorf("got exit code %d, want 1\n%s", exitCode, output)
	}
	if !strings.Contains(string(output), "address already in use") {
		t.Errorf("port error is missing in the output\n%s", output)
	}
}
