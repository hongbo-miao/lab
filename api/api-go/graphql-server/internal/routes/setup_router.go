package routes

import (
	"github.com/aws/aws-sdk-go-v2/service/s3"
	"github.com/gin-contrib/logger"
	"github.com/gin-gonic/gin"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/controllers"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/handlers"
	"github.com/hongbo-miao/lab/api/api-go/graphql-server/internal/resolvers"
	"github.com/valkey-io/valkey-go"
	"go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin"
)

func SetupRouter(env string, valkeyClient valkey.Client, s3Client *s3.Client, resolver *resolvers.Resolver) *gin.Engine {
	r := gin.New()
	r.Use(otelgin.Middleware("hm-graphql-server"))
	r.Use(gin.Recovery())
	if env == "development" {
		r.Use(handlers.CORSHandler())
	}
	r.Use(logger.SetLogger())
	r.GET("/", controllers.Health)
	r.GET("/metrics", handlers.PrometheusHandler())
	r.POST("/graphql", handlers.GraphQLHandler(valkeyClient, resolver))
	r.POST("/hasura/update-seed", controllers.UpdateSeed)
	r.POST("/hasura/role-event-trigger", controllers.RoleEventTrigger)
	r.POST("/upload", controllers.Upload(s3Client))
	return r
}
