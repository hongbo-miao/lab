package controllers

import (
	"context"
	"github.com/gin-gonic/gin"
	"github.com/hongbo-miao/lab/api/api-go/config-loader/internal/utils"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/rs/zerolog/log"
	"net/http"
	"time"
)

const (
	tokenKey       = "token"
	requestTimeout = 5 * time.Second
)

// HideToken must run before the logger and tracer, which record the query string.
func HideToken(c *gin.Context) {
	query := c.Request.URL.Query()
	if query.Has(tokenKey) {
		c.Set(tokenKey, query.Get(tokenKey))
		query.Del(tokenKey)
		c.Request.URL.RawQuery = query.Encode()
	}
}

func Config(pg *pgxpool.Pool) gin.HandlerFunc {
	fn := func(c *gin.Context) {
		token := c.GetString(tokenKey)
		opalClientID, err := utils.VerifyJWTTokenAndExtractOPALClientID(token)
		if err != nil {
			log.Error().Err(err).Msg("VerifyJWTTokenAndExtractOPALClientID")
			c.JSON(http.StatusUnauthorized, gin.H{
				"error": "invalid token",
			})
			return
		}

		ctx, cancel := context.WithTimeout(c.Request.Context(), requestTimeout)
		defer cancel()
		opalClientConfig, err := utils.FetchOPALClientConfig(ctx, pg, opalClientID)
		if err != nil {
			log.Error().Err(err).Msg("FetchOPALClientConfig")
			c.JSON(http.StatusInternalServerError, gin.H{
				"error": "something bad happened",
			})
			return
		}

		c.JSON(http.StatusOK, opalClientConfig)
	}
	return fn
}
