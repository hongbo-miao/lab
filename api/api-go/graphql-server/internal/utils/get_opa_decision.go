package utils

import (
	"context"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/policies"
	"github.com/open-policy-agent/opa/v1/rego"
	"github.com/open-policy-agent/opa/v1/storage/inmem"
	"github.com/open-policy-agent/opa/v1/util"
	"github.com/rs/zerolog/log"
)

var policyPath = "app.rbac.rego"
var defaultQuery = "data.app.rbac.allow"

type OPA struct {
	Decision bool `json:"decision"`
}

func getResult(ctx context.Context, query rego.PreparedEvalQuery, input map[string]interface{}) (bool, error) {
	results, err := query.Eval(ctx, rego.EvalInput(input))
	if err != nil {
		log.Error().Err(err).Msg("query.Eval")
		return false, err
	}
	return results.Allowed(), nil
}

func GetOPADecision(ctx context.Context, uid string, action string, resource string) (*OPA, error) {
	me, err := GetMe(ctx, uid)
	if err != nil {
		log.Error().Err(err).Msg("GetMe")
		return nil, err
	}

	input := map[string]interface{}{
		"roles":    me.Roles,
		"action":   action,
		"resource": resource,
	}

	data := policies.ReadData()
	var json map[string]interface{}
	err = util.UnmarshalJSON(data, &json)
	if err != nil {
		log.Error().Err(err).Msg("UnmarshalJSON")
		return nil, err
	}
	store := inmem.NewFromObject(json)
	policy := policies.ReadPolicy()

	query, err := rego.New(
		rego.Query(defaultQuery),
		rego.Store(store),
		rego.Module(policyPath, string(policy)),
	).PrepareForEval(ctx)

	if err != nil {
		log.Error().Err(err).Msg("PrepareForEval")
		return nil, err
	}

	decision, err := getResult(ctx, query, input)
	if err != nil {
		return nil, err
	}
	return &OPA{
		Decision: decision,
	}, nil
}
