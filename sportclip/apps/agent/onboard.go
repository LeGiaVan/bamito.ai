package main

import (
	"encoding/json"
	"log"
	"net/http"
	"os/exec"
	"strings"
	"time"
)

func serveOnboard(dataDir string, onSaved func()) error {
	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		_, _ = w.Write(onboardHTML)
	})
	mux.HandleFunc("/local/discover", func(w http.ResponseWriter, r *http.Request) {
		writeJSON(w, map[string]any{"cameras": discoverONVIF(3 * time.Second)})
	})
	mux.HandleFunc("/local/activate", func(w http.ResponseWriter, r *http.Request) {
		var in struct {
			APIBase    string `json:"api_base"`
			SetupToken string `json:"setup_token"`
		}
		if err := json.NewDecoder(r.Body).Decode(&in); err != nil {
			writeErr(w, 400, err.Error())
			return
		}
		cfg, err := activateCloud(in.APIBase, in.SetupToken)
		if err != nil {
			writeErr(w, 400, err.Error())
			return
		}
		writeJSON(w, map[string]any{
			"venue_name": cfg.VenueName,
			"srt_host":   cfg.SRTHost,
			"srt_port":   cfg.SRTPort,
			"ingest_url": cfg.IngestURL,
			"courts":     cfg.Maps,
		})
	})
	mux.HandleFunc("/local/save", func(w http.ResponseWriter, r *http.Request) {
		var in struct {
			APIBase    string `json:"api_base"`
			SetupToken string `json:"setup_token"`
			Maps       []struct {
				CourtID string `json:"court_id"`
				RTSP    string `json:"rtsp"`
			} `json:"maps"`
		}
		if err := json.NewDecoder(r.Body).Decode(&in); err != nil {
			writeErr(w, 400, err.Error())
			return
		}
		cfg, err := activateCloud(in.APIBase, in.SetupToken)
		if err != nil {
			writeErr(w, 400, err.Error())
			return
		}
		var maps []Mapping
		for _, m := range in.Maps {
			rtsp := strings.TrimSpace(m.RTSP)
			if rtsp == "" {
				continue
			}
			item := Mapping{CourtID: m.CourtID, RTSP: rtsp}
			if existing := cfg.mapping(m.CourtID); existing != nil {
				item.Name = existing.Name
				item.StreamToken = existing.StreamToken
			}
			maps = append(maps, item)
		}
		cfg.Maps = maps
		if err := saveConfig(dataDir, cfg); err != nil {
			writeErr(w, 500, err.Error())
			return
		}
		writeJSON(w, map[string]any{"ok": true, "message": "Đã lưu cấu hình. Agent bắt đầu đẩy luồng."})
		if onSaved != nil {
			go onSaved()
		}
	})
	addr := "127.0.0.1:17890"
	log.Println("onboarding http://" + addr)
	go openBrowser("http://" + addr)
	return http.ListenAndServe(addr, mux)
}

func writeJSON(w http.ResponseWriter, v any) {
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}

func writeErr(w http.ResponseWriter, code int, msg string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(map[string]string{"error": msg})
}

func openBrowser(url string) {
	_ = exec.Command("cmd", "/c", "start", "", url).Start()
}
