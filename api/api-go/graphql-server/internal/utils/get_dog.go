package utils

import (
	"context"
	"errors"

	"github.com/dgraph-io/dgo/v250"
	"github.com/go-resty/resty/v2"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/types"
	"github.com/rs/zerolog/log"
)

func GetDog(ctx context.Context, dgraphClient *dgo.Dgraph, opaClient *resty.Client, myID string, dogID string) (*types.Dog, error) {
	res, err := GetOPALDecision(ctx, dgraphClient, opaClient, myID, "read", "dog")
	if err != nil {
		log.Error().Err(err).Msg("GetDog")
		return nil, err
	}
	if !res.Decision {
		return nil, errors.New("no permission")
	}
	return &types.Dog{
		ID:   dogID,
		Name: "Bella",
	}, nil
}
