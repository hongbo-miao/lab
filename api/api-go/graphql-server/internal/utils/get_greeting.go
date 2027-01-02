package utils

import (
	"context"
	greet "github.com/hongbo-miao/lab/api/api-go/graphql-server/proto/greet/v1"
	"github.com/rs/zerolog/log"
)

type Greeting struct {
	Content string `json:"content"`
}

func GetGreeting(ctx context.Context, greetClient greet.GreetServiceClient, firstName string, lastName string) (*Greeting, error) {
	req := &greet.GreetRequest{
		FirstName: firstName,
		LastName:  lastName,
	}

	res, err := greetClient.Greet(ctx, req)
	if err != nil {
		log.Error().Err(err).Msg("greetClient.Greet")
		return nil, err
	}

	return &Greeting{
		Content: res.Result,
	}, nil
}
