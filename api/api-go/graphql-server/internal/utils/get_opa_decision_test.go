package utils

import (
	"context"
	"testing"

	"github.com/open-policy-agent/opa/v1/rego"
	"github.com/stretchr/testify/assert"
	"github.com/stretchr/testify/require"
)

func TestGetResult(t *testing.T) {
	tests := map[string]struct {
		policy   string
		decision bool
		hasError bool
	}{
		"allowed":          {policy: "allow := true", decision: true},
		"denied":           {policy: "allow := false"},
		"undefined":        {policy: "allow if false"},
		"evaluation error": {policy: "allow := true\nallow := false", hasError: true},
	}
	for name, tt := range tests {
		t.Run(name, func(t *testing.T) {
			query, err := rego.New(
				rego.Query(defaultQuery),
				rego.Module(policyPath, "package app.rbac\n"+tt.policy),
			).PrepareForEval(context.Background())
			require.NoError(t, err)

			decision, err := getResult(context.Background(), query, map[string]interface{}{})
			assert.Equal(t, tt.decision, decision)
			assert.Equal(t, tt.hasError, err != nil)
		})
	}
}
