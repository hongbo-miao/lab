package main

import (
	"bytes"
	"compress/gzip"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"strings"
	"testing"

	"github.com/rs/zerolog"
	"github.com/rs/zerolog/log"
)

func TestMainFailsWhenPortIsInUse(t *testing.T) {
	if os.Getenv("SHOULD_RUN_MAIN") == "true" {
		main()
		return
	}

	lis, err := net.Listen("tcp", ":0")
	if err != nil {
		t.Fatal(err)
	}
	defer func() { _ = lis.Close() }()
	_, port, err := net.SplitHostPort(lis.Addr().String())
	if err != nil {
		t.Fatal(err)
	}

	cmd := exec.Command(os.Args[0], "-test.run=^TestMainFailsWhenPortIsInUse$")
	cmd.Env = append(os.Environ(), "SHOULD_RUN_MAIN=true", "PORT="+port)
	output, _ := cmd.CombinedOutput()
	if exitCode := cmd.ProcessState.ExitCode(); exitCode != 1 {
		t.Errorf("got exit code %d, want 1\n%s", exitCode, output)
	}
	if !strings.Contains(string(output), "address already in use") {
		t.Errorf("port error is missing in the output\n%s", output)
	}
}

func TestLogsDecompressesGzipBody(t *testing.T) {
	var logs bytes.Buffer
	previousLogger := log.Logger
	log.Logger = zerolog.New(&logs)
	t.Cleanup(func() { log.Logger = previousLogger })

	var body bytes.Buffer
	gzipWriter := gzip.NewWriter(&body)
	if _, err := gzipWriter.Write([]byte("decision-1")); err != nil {
		t.Fatal(err)
	}
	if err := gzipWriter.Close(); err != nil {
		t.Fatal(err)
	}

	w := httptest.NewRecorder()
	req := httptest.NewRequest(http.MethodPost, "/logs", &body)
	req.Header.Set("Content-Encoding", "gzip")
	newRouter().ServeHTTP(w, req)

	if w.Code != http.StatusOK {
		t.Errorf("got status %d, want %d", w.Code, http.StatusOK)
	}
	if !strings.Contains(logs.String(), "decision-1") {
		t.Errorf("decision is missing in the log: %s", logs.String())
	}
}
