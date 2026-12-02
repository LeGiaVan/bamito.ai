package main

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"time"
)

type child struct {
	name string
	cmd  *exec.Cmd
}

type Supervisor struct {
	dataDir string
	binDir  string
	cfg     *Config
	mu      sync.Mutex
	kids    []*child
	started time.Time
	cancel  context.CancelFunc
}

func (s *Supervisor) writeMediaMTX() (string, error) {
	yml := filepath.Join(s.dataDir, "mediamtx.yml")
	var b strings.Builder
	b.WriteString("logLevel: info\n")
	b.WriteString("rtsp: true\nrtspAddress: 127.0.0.1:8555\n")
	b.WriteString("rtmp: false\nhls: false\nwebrtc: false\nsrt: false\n")
	b.WriteString("api: true\napiAddress: 127.0.0.1:9998\n")
	b.WriteString("authInternalUsers:\n")
	b.WriteString("  - user: any\n    pass:\n    ips: ['127.0.0.1', '::1']\n")
	b.WriteString("    permissions:\n      - action: publish\n      - action: read\n      - action: api\n")
	b.WriteString("pathDefaults:\n  rtspTransport: tcp\n")
	b.WriteString("paths:\n")
	for _, m := range s.cfg.Maps {
		if m.RTSP == "" {
			continue
		}
		b.WriteString("  " + m.CourtID + ":\n")
		if strings.HasPrefix(m.RTSP, "file:") {
			b.WriteString("    source: publisher\n")
		} else {
			b.WriteString("    source: " + strconv.Quote(m.RTSP) + "\n")
			b.WriteString("    rtspTransport: tcp\n")
		}
	}
	if err := os.WriteFile(yml, []byte(b.String()), 0o644); err != nil {
		return "", err
	}
	return yml, nil
}

func (s *Supervisor) startCmd(name string, cmd *exec.Cmd) error {
	logPath := filepath.Join(s.dataDir, "logs", name+".log")
	_ = os.MkdirAll(filepath.Dir(logPath), 0o755)
	f, err := os.OpenFile(logPath, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644)
	if err != nil {
		return err
	}
	cmd.Stdout = f
	cmd.Stderr = f
	if err := cmd.Start(); err != nil {
		f.Close()
		return err
	}
	s.mu.Lock()
	s.kids = append(s.kids, &child{name: name, cmd: cmd})
	s.mu.Unlock()
	go func() {
		_ = cmd.Wait()
		f.Close()
	}()
	return nil
}

func (s *Supervisor) Start(ctx context.Context) error {
	s.started = time.Now()
	if err := os.MkdirAll(filepath.Join(s.dataDir, "logs"), 0o755); err != nil {
		return err
	}
	yml, err := s.writeMediaMTX()
	if err != nil {
		return err
	}
	mtx := exec.CommandContext(ctx, filepath.Join(s.binDir, "mediamtx.exe"), yml)
	mtx.Dir = s.dataDir
	if err := s.startCmd("mediamtx", mtx); err != nil {
		return err
	}
	time.Sleep(800 * time.Millisecond)

	ff := filepath.Join(s.binDir, "ffmpeg.exe")
	for _, m := range s.cfg.Maps {
		if m.RTSP == "" {
			continue
		}
		if strings.HasPrefix(m.RTSP, "file:") {
			file := strings.TrimPrefix(m.RTSP, "file:")
			pub := exec.CommandContext(ctx, ff,
				"-hide_banner", "-loglevel", "warning", "-re", "-stream_loop", "-1",
				"-fflags", "+genpts", "-i", file,
				"-vf", "scale=-2:720",
				"-c:v", "libx264", "-profile:v", "baseline", "-level", "3.1",
				"-preset", "veryfast", "-tune", "zerolatency",
				"-pix_fmt", "yuv420p", "-g", "48", "-bf", "0",
				"-b:v", "1400k", "-maxrate", "1800k", "-bufsize", "2800k",
				"-c:a", "aac", "-ac", "2", "-ar", "44100", "-b:a", "96k",
				"-f", "rtsp", "-rtsp_transport", "tcp",
				"rtsp://127.0.0.1:8555/"+m.CourtID,
			)
			if err := s.startCmd("pub-"+m.CourtID, pub); err != nil {
				log.Println("pub", m.CourtID, err)
			}
			time.Sleep(500 * time.Millisecond)
		}
		ingest := strings.TrimSpace(s.cfg.IngestURL)
		var dest string
		if ingest != "" {
			dest = strings.TrimRight(ingest, "/") + "/" + m.CourtID + "?token=" + url.QueryEscape(m.StreamToken)
		} else {
			dest = fmt.Sprintf("srt://%s:%d?streamid=publish:%s:publisher:%s&pkt_size=1316",
				s.cfg.SRTHost, s.cfg.SRTPort, m.CourtID, m.StreamToken)
		}
		args := []string{
			"-hide_banner", "-loglevel", "warning",
			"-fflags", "+genpts+igndts", "-avoid_negative_ts", "make_zero",
			"-rtsp_transport", "tcp",
			"-i", "rtsp://127.0.0.1:8555/" + m.CourtID,
			"-c", "copy", "-f", "mpegts",
		}
		if ingest != "" {
			args = append(args, "-method", "PUT", dest)
		} else {
			args = append(args, dest)
		}
		push := exec.CommandContext(ctx, ff, args...)
		if err := s.startCmd("srt-"+m.CourtID, push); err != nil {
			log.Println("srt", m.CourtID, err)
		}
	}

	if strings.TrimSpace(s.cfg.CloudflaredToken) != "" {
		cf := exec.CommandContext(ctx, filepath.Join(s.binDir, "cloudflared.exe"),
			"tunnel", "run", "--token", s.cfg.CloudflaredToken)
		if err := s.startCmd("cloudflared", cf); err != nil {
			log.Println("cloudflared", err)
		}
	}

	go s.heartbeatLoop(ctx)
	go s.reapLoop(ctx)
	return nil
}

func (s *Supervisor) reapLoop(ctx context.Context) {
	t := time.NewTicker(5 * time.Second)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-t.C:
			s.mu.Lock()
			for _, k := range s.kids {
				if k.cmd.ProcessState != nil && k.cmd.ProcessState.Exited() {
					log.Println("child exited", k.name)
				}
			}
			s.mu.Unlock()
		}
	}
}

func (s *Supervisor) Stop() {
	s.mu.Lock()
	defer s.mu.Unlock()
	for i := len(s.kids) - 1; i >= 0; i-- {
		k := s.kids[i]
		if k.cmd.Process != nil {
			_ = k.cmd.Process.Kill()
		}
	}
}

func (s *Supervisor) courtStatus() []map[string]any {
	out := []map[string]any{}
	ready := map[string]bool{}
	resp, err := http.Get("http://127.0.0.1:9998/v3/paths/list")
	if err == nil {
		defer resp.Body.Close()
		var payload struct {
			Items []struct {
				Name  string `json:"name"`
				Ready bool   `json:"ready"`
			} `json:"items"`
		}
		_ = json.NewDecoder(resp.Body).Decode(&payload)
		for _, it := range payload.Items {
			ready[it.Name] = it.Ready
		}
	}
	for _, m := range s.cfg.Maps {
		st := map[string]any{"court_id": m.CourtID, "online": ready[m.CourtID], "error": ""}
		if !ready[m.CourtID] {
			st["error"] = "path not ready"
		}
		out = append(out, st)
	}
	return out
}

func (s *Supervisor) heartbeatLoop(ctx context.Context) {
	t := time.NewTicker(30 * time.Second)
	defer t.Stop()
	send := func() {
		host, _ := os.Hostname()
		body, _ := json.Marshal(map[string]any{
			"setup_token": s.cfg.SetupToken,
			"hostname":    host,
			"uptime_s":    int(time.Since(s.started).Seconds()),
			"courts":      s.courtStatus(),
		})
		url := strings.TrimRight(s.cfg.APIBase, "/") + "/api/v1/agent/heartbeat"
		req, _ := http.NewRequestWithContext(ctx, http.MethodPost, url, bytes.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			log.Println("heartbeat", err)
			return
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
	}
	send()
	for {
		select {
		case <-ctx.Done():
			return
		case <-t.C:
			send()
		}
	}
}

func activateCloud(apiBase, token string) (*Config, error) {
	payload, _ := json.Marshal(map[string]string{"setup_token": token})
	resp, err := http.Post(strings.TrimRight(apiBase, "/")+"/api/v1/agent/activate", "application/json", bytes.NewReader(payload))
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()
	raw, _ := io.ReadAll(resp.Body)
	if resp.StatusCode >= 300 {
		return nil, fmt.Errorf("activate %s: %s", resp.Status, raw)
	}
	var data struct {
		VenueName        string `json:"venue_name"`
		SRTHost          string `json:"srt_host"`
		SRTPort          int    `json:"srt_port"`
		IngestURL        string `json:"ingest_url"`
		CloudflaredToken string `json:"cloudflared_token"`
		Courts           []struct {
			CourtID     string `json:"court_id"`
			Name        string `json:"name"`
			StreamToken string `json:"stream_token"`
		} `json:"courts"`
	}
	if err := json.Unmarshal(raw, &data); err != nil {
		return nil, err
	}
	cfg := &Config{
		APIBase:          apiBase,
		SetupToken:       token,
		SRTHost:          data.SRTHost,
		SRTPort:          data.SRTPort,
		IngestURL:        data.IngestURL,
		CloudflaredToken: data.CloudflaredToken,
		VenueName:        data.VenueName,
	}
	for _, c := range data.Courts {
		cfg.Maps = append(cfg.Maps, Mapping{
			CourtID:     c.CourtID,
			Name:        c.Name,
			StreamToken: c.StreamToken,
		})
	}
	return cfg, nil
}
