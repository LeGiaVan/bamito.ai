//go:build windows

package main

import (
	"log"
	"os"
	"os/exec"
	"path/filepath"
	"time"

	"golang.org/x/sys/windows/svc"
	"golang.org/x/sys/windows/svc/eventlog"
	"golang.org/x/sys/windows/svc/mgr"
)

const serviceName = "SportClipAgent"

type agentService struct {
	dataDir string
}

func (a *agentService) Execute(_ []string, r <-chan svc.ChangeRequest, changes chan<- svc.Status) (bool, uint32) {
	changes <- svc.Status{State: svc.StartPending}
	stop := make(chan struct{})
	go func() {
		if err := runSupervisor(a.dataDir); err != nil {
			log.Println("supervisor", err)
		}
		close(stop)
	}()
	changes <- svc.Status{State: svc.Running, Accepts: svc.AcceptStop | svc.AcceptShutdown}
	for {
		select {
		case <-stop:
			changes <- svc.Status{State: svc.StopPending}
			return false, 0
		case c := <-r:
			switch c.Cmd {
			case svc.Interrogate:
				changes <- c.CurrentStatus
			case svc.Stop, svc.Shutdown:
				changes <- svc.Status{State: svc.StopPending}
				return false, 0
			}
		}
	}
}

func runWindowsService(dataDir string) error {
	elog, _ := eventlog.Open(serviceName)
	if elog != nil {
		defer elog.Close()
	}
	return svc.Run(serviceName, &agentService{dataDir: dataDir})
}

func installService(exe, dataDir string) error {
	m, err := mgr.Connect()
	if err != nil {
		return err
	}
	defer m.Disconnect()
	s, err := m.OpenService(serviceName)
	if err == nil {
		s.Close()
		_ = uninstallService()
		time.Sleep(time.Second)
	}
	cfg := mgr.Config{
		DisplayName:      "SportClip Agent",
		Description:      "Keo camera san va day SRT len SportClip Cloud",
		StartType:        mgr.StartAutomatic,
		DelayedAutoStart: true,
	}
	s, err = m.CreateService(serviceName, exe, cfg, "run", "--data-dir", dataDir)
	if err != nil {
		return err
	}
	defer s.Close()
	_ = eventlog.InstallAsEventCreate(serviceName, eventlog.Error|eventlog.Warning|eventlog.Info)
	firewallAllow(exe)
	if err := s.Start("run", "--data-dir", dataDir); err != nil {
		return err
	}
	_ = exec.Command("sc.exe", "failure", serviceName, "reset=", "60", "actions=", "restart/5000/restart/5000/restart/5000").Run()
	return nil
}

func uninstallService() error {
	m, err := mgr.Connect()
	if err != nil {
		return err
	}
	defer m.Disconnect()
	s, err := m.OpenService(serviceName)
	if err != nil {
		return err
	}
	defer s.Close()
	_, _ = s.Control(svc.Stop)
	_ = eventlog.Remove(serviceName)
	return s.Delete()
}

func firewallAllow(exe string) {
	_ = exec.Command("netsh", "advfirewall", "firewall", "delete", "rule", "name=SportClip Agent").Run()
	_ = exec.Command("netsh", "advfirewall", "firewall", "add", "rule",
		"name=SportClip Agent", "dir=out", "action=allow", "program="+exe, "enable=yes").Run()
	_ = exec.Command("netsh", "advfirewall", "firewall", "add", "rule",
		"name=SportClip WS-Discovery", "dir=in", "action=allow", "protocol=UDP", "localport=3702", "enable=yes").Run()
}

func copySelf(dataDir string) (string, error) {
	self, err := os.Executable()
	if err != nil {
		return "", err
	}
	dest := filepath.Join(dataDir, "SportClipAgent.exe")
	if self == dest {
		return dest, nil
	}
	in, err := os.ReadFile(self)
	if err != nil {
		return "", err
	}
	if err := os.WriteFile(dest, in, 0o755); err != nil {
		return "", err
	}
	return dest, nil
}
