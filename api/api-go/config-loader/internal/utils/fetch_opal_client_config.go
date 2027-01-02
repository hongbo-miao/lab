package utils

import (
	"context"
	"encoding/json"
	"github.com/jackc/pgx/v5/pgxpool"
	"github.com/rs/zerolog/log"
)

type EntryConfigConnectionParams struct {
	Password string `json:"password"`
}
type EntryConfig struct {
	Fetcher          string                      `json:"fetcher"`
	Query            string                      `json:"query"`
	ConnectionParams EntryConfigConnectionParams `json:"connection_params"`
	DictKey          string                      `json:"dict_key"`
}
type Entry struct {
	URL     string      `json:"url"`
	Config  EntryConfig `json:"config"`
	Topics  []string    `json:"topics"`
	DstPath string      `json:"dst_path"`
}
type OPALClientConfig struct {
	Entries []Entry `json:"entries"`
}
type OPALClient struct {
	OPALClientID string
	Config       string
}

func FetchOPALClientConfig(ctx context.Context, pg *pgxpool.Pool, opalClientID string) (*OPALClientConfig, error) {
	log.Info().Str("opalClientID", opalClientID).Msg("FetchOPALClientConfig")

	opalClient := new(OPALClient)
	err := pg.QueryRow(ctx, "SELECT config FROM opal_client WHERE id = $1", opalClientID).Scan(&opalClient.Config)
	if err != nil {
		log.Error().Err(err).Msg("pg.QueryRow")
		return nil, err
	}

	var opalClientConfig OPALClientConfig
	err = json.Unmarshal([]byte(opalClient.Config), &opalClientConfig)
	if err != nil {
		log.Error().Err(err).Msg("json.Unmarshal")
		return nil, err
	}

	return &opalClientConfig, nil
}
