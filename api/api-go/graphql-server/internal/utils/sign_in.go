package utils

import (
	"context"
	"errors"

	"github.com/dgraph-io/dgo/v250"
	"github.com/rs/zerolog/log"
)

type JWT struct {
	ID       string `json:"id"`
	Name     string `json:"name"`
	JWTToken string `json:"jwtToken"`
}

func SignIn(ctx context.Context, dgraphClient *dgo.Dgraph, jwtSecret string, email string, password string) (*JWT, error) {
	user, err := GetUserByEmail(ctx, dgraphClient, email)
	if err != nil {
		log.Error().Err(err).Msg("GetUserByEmail")
		return nil, err
	}

	isPasswordValid, err := VerifyPassword(ctx, dgraphClient, user.ID, password)
	if err != nil {
		log.Error().Err(err).Msg("VerifyPassword")
		return nil, err
	}
	if !isPasswordValid {
		return nil, errors.New("not valid password")
	}

	jwtToken, err := GenerateJWTToken(jwtSecret, user.ID)
	if err != nil {
		log.Error().Err(err).Msg("GenerateJWTToken")
		return nil, err
	}

	return &JWT{
		ID:       user.ID,
		Name:     user.Name,
		JWTToken: jwtToken,
	}, nil
}
