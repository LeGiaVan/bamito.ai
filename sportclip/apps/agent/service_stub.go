//go:build !windows

package main

import "fmt"

func runWindowsService(dataDir string) error { return fmt.Errorf("windows only") }
func installService(exe, dataDir string) error {
	return fmt.Errorf("windows only")
}
func uninstallService() error { return fmt.Errorf("windows only") }
func copySelf(dataDir string) (string, error) {
	return "", fmt.Errorf("windows only")
}
