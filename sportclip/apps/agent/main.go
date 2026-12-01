package main

import (
	"context"
	"flag"
	"fmt"
	"io"
	"log"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"

	"golang.org/x/sys/windows/svc"
)

var (
	activeSup *Supervisor
)

func main() {
	log.SetFlags(log.LstdFlags | log.Lshortfile)
	dataDir := flag.String("data-dir", defaultDataDir(), "thu muc ProgramData")
	flag.Parse()
	args := flag.Args()
	cmd := ""
	if len(args) > 0 {
		cmd = args[0]
	}

	inService, _ := svc.IsWindowsService()
	if inService || cmd == "run" {
		if inService && cmd != "run" {
			if err := runWindowsService(*dataDir); err != nil {
				log.Fatal(err)
			}
			return
		}
		if err := runSupervisor(*dataDir); err != nil {
			log.Fatal(err)
		}
		return
	}

	switch cmd {
	case "install":
		if err := doInstall(*dataDir); err != nil {
			log.Fatal(err)
		}
	case "uninstall":
		if err := uninstallService(); err != nil {
			log.Fatal(err)
		}
		fmt.Println("Da go service.")
	case "console":
		if err := runSupervisor(*dataDir); err != nil {
			log.Fatal(err)
		}
	case "onboard":
		if err := runOnboard(*dataDir, false); err != nil {
			log.Fatal(err)
		}
	default:
		if _, err := loadConfig(*dataDir); err != nil {
			if err := runOnboard(*dataDir, true); err != nil {
				log.Fatal(err)
			}
			return
		}
		if err := doInstall(*dataDir); err != nil {
			log.Println("khong cai duoc service (can Admin), chay console:", err)
			if err := runSupervisor(*dataDir); err != nil {
				log.Fatal(err)
			}
		} else {
			fmt.Println("Da cai SportClip Agent (Windows Service). Co the dong cua so nay.")
		}
	}
}

func setupLogging(dataDir string) {
	_ = os.MkdirAll(filepath.Join(dataDir, "logs"), 0o755)
	f, err := os.OpenFile(filepath.Join(dataDir, "logs", "agent.log"), os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o644)
	if err == nil {
		log.SetOutput(io.MultiWriter(os.Stdout, f))
	}
}

func runSupervisor(dataDir string) error {
	setupLogging(dataDir)
	cfg, err := loadConfig(dataDir)
	if err != nil {
		return fmt.Errorf("chua co config: %w", err)
	}
	binDir, err := extractBins(dataDir)
	if err != nil {
		return err
	}
	ctx, cancel := context.WithCancel(context.Background())
	sup := &Supervisor{dataDir: dataDir, binDir: binDir, cfg: cfg, cancel: cancel}
	activeSup = sup
	if err := sup.Start(ctx); err != nil {
		cancel()
		return err
	}
	ch := make(chan os.Signal, 1)
	signal.Notify(ch, os.Interrupt, syscall.SIGTERM)
	<-ch
	cancel()
	sup.Stop()
	time.Sleep(300 * time.Millisecond)
	return nil
}

func runOnboard(dataDir string, installAfter bool) error {
	if _, err := extractBins(dataDir); err != nil {
		return err
	}
	saved := make(chan struct{}, 1)
	go func() {
		if err := serveOnboard(dataDir, func() { saved <- struct{}{} }); err != nil {
			log.Println(err)
		}
	}()
	<-saved
	if !installAfter {
		return runSupervisor(dataDir)
	}
	if err := doInstall(dataDir); err != nil {
		log.Println("khong cai duoc service (can Admin), chay trong cua so nay:", err)
		return runSupervisor(dataDir)
	}
	fmt.Println("Da cai Windows Service SportClip Agent. Co the dong cua so nay.")
	time.Sleep(2 * time.Second)
	return nil
}

func doInstall(dataDir string) error {
	if _, err := loadConfig(dataDir); err != nil {
		return err
	}
	if _, err := extractBins(dataDir); err != nil {
		return err
	}
	exe, err := copySelf(dataDir)
	if err != nil {
		return err
	}
	return installService(exe, dataDir)
}
