package main

import (
	"context"
	"github.com/gin-contrib/logger"
	"github.com/gin-gonic/gin"
	"github.com/hongbo-miao/lab/api/api-go/config-loader/internal/controllers"
	"github.com/hongbo-miao/lab/api/api-go/config-loader/internal/handlers"
	"github.com/hongbo-miao/lab/api/api-go/config-loader/internal/utils"
	"github.com/rs/zerolog/log"
	"go.opentelemetry.io/contrib/instrumentation/github.com/gin-gonic/gin/otelgin"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

func main() {
	utils.InitLogger()
	config := utils.GetConfig()
	shutdownTracer := utils.InitTracer()
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	log.Info().
		Str("AppEnv", config.AppEnv).
		Str("Port", config.Port).
		Str("ShouldEnableServerTLS", config.ShouldEnableServerTLS).
		Str("ConfigLoaderCertPath", config.ConfigLoaderCertPath).
		Str("ConfigLoaderKeyPath", config.ConfigLoaderKeyPath).
		Str("OPALAuthPublicKeyPath", config.OPALAuthPublicKeyPath).
		Str("PostgresHost", config.PostgresHost).
		Str("PostgresPort", config.PostgresPort).
		Str("PostgresDB", config.PostgresDB).
		Str("PostgresUser", config.PostgresUser).
		Msg("main")

	pg := utils.InitPostgres(
		config.PostgresHost,
		config.PostgresPort,
		config.PostgresDB,
		config.PostgresUser,
		config.PostgresPassword)
	defer pg.Close()

	r := gin.New()
	r.Use(controllers.HideToken)
	r.Use(otelgin.Middleware("hm-config-loader"))
	r.Use(gin.Recovery())
	r.Use(logger.SetLogger())
	r.GET("/", controllers.Health)
	r.GET("/metrics", handlers.PrometheusHandler())
	r.GET("/config", controllers.Config(pg))
	r.POST("/opa-db-cdc", controllers.OPADBCDC(pg))
	server := &http.Server{
		Addr:              ":" + config.Port,
		Handler:           r,
		ReadHeaderTimeout: 10 * time.Second,
	}
	serve := server.ListenAndServe
	if config.ShouldEnableServerTLS == "true" {
		serve = func() error {
			return server.ListenAndServeTLS(config.ConfigLoaderCertPath, config.ConfigLoaderKeyPath)
		}
	}
	err := utils.RunServer(ctx, server, serve)
	shutdownTracer()
	if err != nil {
		log.Fatal().Err(err).Msg("utils.RunServer")
	}
}
