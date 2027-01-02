package main

import (
	"net"
	"os"
	"os/exec"
	"strings"
	"testing"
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
