package utils

import (
	"context"
	"errors"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/types"
	"github.com/rs/zerolog/log"
)

func GetGraphQLContextMyID(ctx context.Context) (string, error) {
	myID, _ := ctx.Value(types.ContextKey("myID")).(string)
	if myID == "" {
		err := errors.New("no myID")
		log.Error().Err(err).Msg("GetGraphQLContextMyID")
		return "", err
	}
	return myID, nil
}
