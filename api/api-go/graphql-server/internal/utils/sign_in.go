package utils

import (
	"context"
	"errors"

	"github.com/rs/zerolog/log"
)

type JWT struct {
	ID       string `json:"id"`
	Name     string `json:"name"`
	JWTToken string `json:"jwtToken"`
}

func SignIn(ctx context.Context, email string, password string) (*JWT, error) {
	user, err := GetUserByEmail(ctx, email)
	if err != nil {
		log.Error().Err(err).Msg("GetUserByEmail")
		return nil, err
	}

	isPasswordValid, err := VerifyPassword(ctx, user.ID, password)
	if err != nil {
		log.Error().Err(err).Msg("VerifyPassword")
		return nil, err
	}
	if !isPasswordValid {
		return nil, errors.New("not valid password")
	}

	jwtToken, err := GenerateJWTToken(user.ID)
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
