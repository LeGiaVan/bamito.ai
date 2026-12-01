package main

import (
	"embed"
	"fmt"
	"os"
	"path/filepath"
)

//go:embed bin/mediamtx.exe bin/cloudflared.exe bin/ffmpeg.exe
var embeddedBins embed.FS

func extractBins(dataDir string) (binDir string, err error) {
	binDir = filepath.Join(dataDir, "bin")
	if err = os.MkdirAll(binDir, 0o755); err != nil {
		return "", err
	}
	names := []string{"mediamtx.exe", "cloudflared.exe", "ffmpeg.exe"}
	for _, name := range names {
		raw, readErr := embeddedBins.ReadFile("bin/" + name)
		if readErr != nil {
			return "", fmt.Errorf("thiếu binary nhúng %s: %w", name, readErr)
		}
		dest := filepath.Join(binDir, name)
		if stat, statErr := os.Stat(dest); statErr == nil && stat.Size() == int64(len(raw)) {
			continue
		}
		if err = os.WriteFile(dest, raw, 0o755); err != nil {
			return "", err
		}
	}
	return binDir, nil
}
