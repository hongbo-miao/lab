package utils

import (
	"context"
	greet "github.com/hongbo-miao/lab/api/api-go/graphql-server/proto/greet/v1"
	"github.com/rs/zerolog/log"
	"go.opentelemetry.io/contrib/instrumentation/google.golang.org/grpc/otelgrpc"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

type Greeting struct {
	Content string `json:"content"`
}

func GetGreeting(ctx context.Context, firstName string, lastName string) (*Greeting, error) {
	req := &greet.GreetRequest{
		FirstName: firstName,
		LastName:  lastName,
	}

	config := GetConfig()
	conn, err := grpc.NewClient(
		config.GRPCServerHost+":"+config.GRPCServerPort,
		grpc.WithStatsHandler(otelgrpc.NewClientHandler()),
		grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		log.Error().Err(err).Msg("grpc.NewClient")
		return nil, err
	}
	defer func(conn *grpc.ClientConn) {
		err := conn.Close()
		if err != nil {
			log.Error().Err(err).Msg("conn.Close")
		}
	}(conn)

	c := greet.NewGreetServiceClient(conn)
	res, err := c.Greet(ctx, req)
	if err != nil {
		log.Error().Err(err).Msg("c.Greet")
		return nil, err
	}

	return &Greeting{
		Content: res.Result,
	}, nil
}
