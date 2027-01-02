package main

import (
	"context"
	"github.com/grpc-ecosystem/go-grpc-middleware/v2/interceptors/logging"
	"github.com/grpc-ecosystem/go-grpc-middleware/v2/interceptors/recovery"
	"github.com/hongbo-miao/lab/api/api-go/grpc-server/internal/utils"
	"github.com/hongbo-miao/lab/api/api-go/grpc-server/proto/greet/v1"
	"github.com/rs/zerolog"
	"github.com/rs/zerolog/log"
	"go.opentelemetry.io/contrib/instrumentation/google.golang.org/grpc/otelgrpc"
	"google.golang.org/grpc"
	"net"
	"os"
	"os/signal"
	"syscall"
)

type server struct{}

func (*server) Greet(ctx context.Context, req *v1.GreetRequest) (*v1.GreetResponse, error) {
	firstName := req.GetFirstName()
	result := "Hello " + firstName
	res := &v1.GreetResponse{
		Result: result,
	}
	return res, nil
}

func newServer() *grpc.Server {
	logger := zerolog.New(os.Stderr)

	s := grpc.NewServer(
		grpc.StatsHandler(otelgrpc.NewServerHandler()),
		grpc.ChainUnaryInterceptor(
			logging.UnaryServerInterceptor(utils.InterceptLogger(logger)),
			recovery.UnaryServerInterceptor(),
		),
		grpc.ChainStreamInterceptor(
			logging.StreamServerInterceptor(utils.InterceptLogger(logger)),
			recovery.StreamServerInterceptor(),
		),
	)
	v1.RegisterGreetServiceServer(s, &server{})
	return s
}

func main() {
	config := utils.GetConfig()
	shutdownTracer := utils.InitTracer()
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	log.Info().
		Str("AppEnv", config.AppEnv).
		Str("Port", config.Port).
		Msg("main")

	lis, err := net.Listen("tcp", ":"+config.Port)
	if err != nil {
		log.Fatal().Err(err).Msg("net.Listen")
	}

	err = utils.RunServer(ctx, newServer(), lis)
	shutdownTracer()
	if err != nil {
		log.Fatal().Err(err).Msg("utils.RunServer")
	}
}
