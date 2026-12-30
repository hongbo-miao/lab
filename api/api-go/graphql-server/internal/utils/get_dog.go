package utils

import (
	"context"

	"errors"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/types"
	"github.com/rs/zerolog/log"
)

func GetDog(ctx context.Context, myID string, dogID string) (*types.Dog, error) {
	res, err := GetOPALDecision(ctx, myID, "read", "dog")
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
