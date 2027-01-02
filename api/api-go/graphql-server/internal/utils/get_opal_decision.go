package utils

import (
	"context"

	"github.com/buger/jsonparser"
	"github.com/dgraph-io/dgo/v250"
	"github.com/go-resty/resty/v2"
	"github.com/rs/zerolog/log"
)

type OPAL struct {
	Decision bool `json:"decision"`
}

func GetOPALDecision(ctx context.Context, dgraphClient *dgo.Dgraph, opaClient *resty.Client, uid string, action string, resource string) (*OPAL, error) {
	me, err := GetMe(ctx, dgraphClient, uid)
	if err != nil {
		log.Error().Err(err).Msg("GetMe")
		return nil, err
	}

	body := map[string]interface{}{
		"input": map[string]interface{}{
			"roles":    me.Roles,
			"action":   action,
			"resource": resource,
		},
	}
	res, err := opaClient.R().
		SetContext(ctx).
		SetHeader("Content-Type", "application/json").
		SetBody(body).
		Post("/v1/data/app/rbac/allow")
	if err != nil {
		log.Error().Err(err).Msg("GetOPALDecision")
		return nil, err
	}

	decision, err := jsonparser.GetBoolean(res.Body(), "result")
	if err != nil {
		log.Error().Err(err).Msg("jsonparser.GetBoolean")
		return nil, err
	}

	return &OPAL{
		Decision: decision,
	}, nil
}
