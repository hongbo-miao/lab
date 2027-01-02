package utils

import (
	"context"

	"github.com/dgraph-io/dgo/v250"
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

func NewOPAQuery(ctx context.Context) (rego.PreparedEvalQuery, error) {
	var data map[string]interface{}
	if err := util.UnmarshalJSON(policies.ReadData(), &data); err != nil {
		return rego.PreparedEvalQuery{}, err
	}
	return rego.New(
		rego.Query(defaultQuery),
		rego.Store(inmem.NewFromObject(data)),
		rego.Module(policyPath, string(policies.ReadPolicy())),
	).PrepareForEval(ctx)
}

func getResult(ctx context.Context, query rego.PreparedEvalQuery, input map[string]interface{}) (bool, error) {
	results, err := query.Eval(ctx, rego.EvalInput(input))
	if err != nil {
		log.Error().Err(err).Msg("query.Eval")
		return false, err
	}
	return results.Allowed(), nil
}

func GetOPADecision(ctx context.Context, dgraphClient *dgo.Dgraph, opaQuery rego.PreparedEvalQuery, uid string, action string, resource string) (*OPA, error) {
	me, err := GetMe(ctx, dgraphClient, uid)
	if err != nil {
		log.Error().Err(err).Msg("GetMe")
		return nil, err
	}

	input := map[string]interface{}{
		"roles":    me.Roles,
		"action":   action,
		"resource": resource,
	}

	decision, err := getResult(ctx, opaQuery, input)
	if err != nil {
		return nil, err
	}
	return &OPA{
		Decision: decision,
	}, nil
}
