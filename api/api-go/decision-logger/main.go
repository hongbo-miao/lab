package main

import (
	"github.com/gin-contrib/gzip"
	"github.com/gin-contrib/logger"
	"github.com/gin-gonic/gin"
	"github.com/hongbo-miao/lab/api/api-go/decision-logger/internal/controllers"
	"github.com/hongbo-miao/lab/api/api-go/decision-logger/internal/handlers"
	"github.com/hongbo-miao/lab/api/api-go/decision-logger/internal/utils"
	"github.com/rs/zerolog/log"
	"go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin"
)

func main() {
	utils.InitLogger()
	config := utils.GetConfig()
	utils.InitTracer()
	log.Info().
		Str("AppEnv", config.AppEnv).
		Str("Port", config.Port).
		Msg("main")

	r := gin.New()
	r.Use(otelgin.Middleware("hm-decision-logger"))
	r.Use(gin.Recovery())
	r.Use(logger.SetLogger())
	r.GET("/", controllers.Health)
	r.GET("/metrics", handlers.PrometheusHandler())
	r.Use(gzip.Gzip(gzip.DefaultCompression, gzip.WithDecompressFn(gzip.DefaultDecompressHandle)))
	r.POST("/logs", controllers.Logs)
	err := r.Run(":" + config.Port)
	if err != nil {
		log.Fatal().Err(err).Msg("r.Run")
	}
}
