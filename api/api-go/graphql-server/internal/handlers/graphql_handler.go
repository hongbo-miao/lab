package handlers

import (
	"context"
	"github.com/99designs/gqlgen/graphql"
	"github.com/99designs/gqlgen/graphql/handler"
	"github.com/99designs/gqlgen/graphql/handler/extension"
	"github.com/99designs/gqlgen/graphql/handler/lru"
	"github.com/99designs/gqlgen/graphql/handler/transport"
	"github.com/gin-gonic/gin"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/graph"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/resolvers"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/types"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/utils"
	"github.com/rs/zerolog/log"
	"github.com/valkey-io/valkey-go"
	"github.com/vektah/gqlparser/v2/ast"
	"github.com/vektah/gqlparser/v2/gqlerror"
	"net/http"
)

func addContext(next http.Handler, valkeyClient valkey.Client, jwtSecret string) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		myID, err := utils.VerifyJWTTokenAndExtractMyID(r, jwtSecret)
		if err != nil {
			log.Error().Err(err).Msg("VerifyJWTTokenAndExtractMyID")
		}
		ctx := context.WithValue(r.Context(), types.ContextKey("myID"), myID)
		ctx = context.WithValue(ctx, types.ContextKey("valkeyClient"), valkeyClient)
		next.ServeHTTP(w, r.WithContext(ctx))
	})
}

func GraphQLHandler(valkeyClient valkey.Client, resolver *resolvers.Resolver) gin.HandlerFunc {
	h := handler.New(graph.NewExecutableSchema(graph.Config{
		Resolvers: resolver,
	}))
	h.AddTransport(transport.POST{})
	h.SetQueryCache(lru.New[*ast.QueryDocument](1000))
	// Hasura reads the remote schema through introspection
	h.Use(extension.Introspection{})
	h.SetErrorPresenter(func(ctx context.Context, err error) *gqlerror.Error {
		log.Error().Err(err).Msg("GraphQLHandler")
		return graphql.DefaultErrorPresenter(ctx, err)
	})
	return gin.WrapH(addContext(h, valkeyClient, resolver.JWTSecret))
}
