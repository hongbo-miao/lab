package resolvers

import (
	"github.com/dgraph-io/dgo/v250"
	"github.com/go-resty/resty/v2"
	greet "github.com/hongbo-miao/lab/api/api-go/graphql-server/proto/greet/v1"
	"github.com/open-policy-agent/opa/v1/rego"
)

// This file will not be regenerated automatically.
//
// It serves as dependency injection for your app, add any dependencies you require
// here.

type Resolver struct {
	JWTSecret    string
	DgraphClient *dgo.Dgraph
	GreetClient  greet.GreetServiceClient
	OPAClient    *resty.Client
	OPAQuery     rego.PreparedEvalQuery
}
