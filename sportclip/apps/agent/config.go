package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"runtime"
)

type Mapping struct {
	CourtID     string `json:"court_id"`
	Name        string `json:"name,omitempty"`
	StreamToken string `json:"stream_token,omitempty"`
	RTSP        string `json:"rtsp"`
}

type Config struct {
	APIBase          string    `json:"api_base"`
	SetupToken       string    `json:"setup_token"`
	SRTHost          string    `json:"srt_host"`
	SRTPort          int       `json:"srt_port"`
	IngestURL        string    `json:"ingest_url,omitempty"`
	CloudflaredToken string    `json:"cloudflared_token,omitempty"`
	VenueName        string    `json:"venue_name,omitempty"`
	Maps             []Mapping `json:"maps"`
}

func defaultDataDir() string {
	if dir := os.Getenv("SPORTCLIP_DATA"); dir != "" {
		return dir
	}
	if runtime.GOOS == "windows" {
		return filepath.Join(os.Getenv("ProgramData"), "SportClipAgent")
	}
	home, _ := os.UserHomeDir()
	return filepath.Join(home, ".sportclip-agent")
}

func configPath(dataDir string) string {
	return filepath.Join(dataDir, "config.json")
}

func loadConfig(dataDir string) (*Config, error) {
	raw, err := os.ReadFile(configPath(dataDir))
	if err != nil {
		return nil, err
	}
	var cfg Config
	if err := json.Unmarshal(raw, &cfg); err != nil {
		return nil, err
	}
	return &cfg, nil
}

func saveConfig(dataDir string, cfg *Config) error {
	if err := os.MkdirAll(dataDir, 0o755); err != nil {
		return err
	}
	raw, err := json.MarshalIndent(cfg, "", "  ")
	if err != nil {
		return err
	}
	path := configPath(dataDir)
	tmp := path + ".tmp"
	if err := os.WriteFile(tmp, raw, 0o600); err != nil {
		return err
	}
	return os.Rename(tmp, path)
}

func (c *Config) mapping(courtID string) *Mapping {
	for i := range c.Maps {
		if c.Maps[i].CourtID == courtID {
			return &c.Maps[i]
		}
	}
	return nil
}
