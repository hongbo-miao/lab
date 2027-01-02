package main

import (
	"context"
	"github.com/aws/aws-sdk-go-v2/aws"
	"github.com/aws/aws-sdk-go-v2/credentials"
	"github.com/aws/aws-sdk-go-v2/service/s3"
	"github.com/dgraph-io/dgo/v250"
	"github.com/dgraph-io/dgo/v250/protos/api"
	"github.com/go-resty/resty/v2"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/resolvers"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/routes"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/utils"
	greet "github.com/hongbo-miao/lab/api/api-go/graphql-server/proto/greet/v1"
	"github.com/rs/zerolog/log"
	"github.com/valkey-io/valkey-go"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"syscall"
	"time"
)

func main() {
	utils.InitLogger()
	config := utils.GetConfig()
	shutdownTracer := utils.InitTracer()
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	log.Info().
		Str("AppEnv", config.AppEnv).
		Str("Port", config.Port).
		Str("GRPCServerHost", config.GRPCServerHost).
		Str("GRPCServerPort", config.GRPCServerPort).
		Str("OPAHost", config.OPAHost).
		Str("OPAPort", config.OPAPort).
		Str("DgraphHost", config.DgraphHost).
		Str("DgraphGRPCPort", config.DgraphGRPCPort).
		Str("ValkeyHost", config.ValkeyHost).
		Str("ValkeyPort", config.ValkeyPort).
		Str("ValkeyDB", config.ValkeyDB).
		Str("S3EndpointURL", config.S3EndpointURL).
		Str("S3Region", config.S3Region).
		Str("S3AccessKeyID", config.S3AccessKeyID).
		Msg("main")

	valkeyDB, err := strconv.Atoi(config.ValkeyDB)
	if err != nil {
		log.Fatal().Err(err).Msg("strconv.Atoi")
	}
	valkeyClient, err := valkey.NewClient(valkey.ClientOption{
		InitAddress: []string{config.ValkeyHost + ":" + config.ValkeyPort},
		Password:    config.ValkeyPassword,
		SelectDB:    valkeyDB,
	})
	if err != nil {
		log.Fatal().Err(err).Msg("valkey.NewClient")
	}
	defer valkeyClient.Close()

	s3Client := s3.New(s3.Options{
		BaseEndpoint: aws.String(config.S3EndpointURL),
		Credentials:  credentials.NewStaticCredentialsProvider(config.S3AccessKeyID, config.S3SecretAccessKey, ""),
		Region:       config.S3Region,
		UsePathStyle: true,
	})

	dgraphConn, err := utils.NewGRPCConnection(config.DgraphHost, config.DgraphGRPCPort)
	if err != nil {
		log.Fatal().Err(err).Msg("utils.NewGRPCConnection Dgraph")
	}
	defer func() { _ = dgraphConn.Close() }()

	grpcServerConn, err := utils.NewGRPCConnection(config.GRPCServerHost, config.GRPCServerPort)
	if err != nil {
		log.Fatal().Err(err).Msg("utils.NewGRPCConnection gRPC server")
	}
	defer func() { _ = grpcServerConn.Close() }()

	opaQuery, err := utils.NewOPAQuery(ctx)
	if err != nil {
		log.Fatal().Err(err).Msg("utils.NewOPAQuery")
	}

	r := routes.SetupRouter(config.AppEnv, valkeyClient, s3Client, &resolvers.Resolver{
		JWTSecret: config.JWTSecret,
		//nolint:staticcheck // dgo.NewClient, the replacement, fails when Dgraph is not up yet
		DgraphClient: dgo.NewDgraphClient(api.NewDgraphClient(dgraphConn)),
		GreetClient:  greet.NewGreetServiceClient(grpcServerConn),
		OPAClient:    resty.New().SetBaseURL("http://" + config.OPAHost + ":" + config.OPAPort),
		OPAQuery:     opaQuery,
	})
	server := &http.Server{
		Addr:              ":" + config.Port,
		Handler:           r,
		ReadHeaderTimeout: 10 * time.Second,
	}
	err = utils.RunServer(ctx, server, server.ListenAndServe)
	shutdownTracer()
	if err != nil {
		log.Fatal().Err(err).Msg("utils.RunServer")
	}
}
