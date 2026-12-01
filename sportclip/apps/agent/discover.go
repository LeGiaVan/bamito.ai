package main

import (
	"fmt"
	"net"
	"regexp"
	"strings"
	"time"
)

type Camera struct {
	IP    string `json:"ip"`
	Name  string `json:"name"`
	XAddr string `json:"xaddr"`
	RTSP  string `json:"rtsp"`
}

func discoverONVIF(timeout time.Duration) []Camera {
	probe := `<?xml version="1.0" encoding="UTF-8"?>
<e:Envelope xmlns:e="http://www.w3.org/2003/05/soap-envelope"
 xmlns:w="http://schemas.xmlsoap.org/ws/2004/08/addressing"
 xmlns:d="http://schemas.xmlsoap.org/ws/2005/04/discovery"
 xmlns:dn="http://www.onvif.org/ver10/network/wsdl">
 <e:Header>
  <w:MessageID>uuid:sportclip-probe</w:MessageID>
  <w:To e:mustUnderstand="true">urn:schemas-xmlsoap-org:ws:2005:04:discovery</w:To>
  <w:Action a:mustUnderstand="true" xmlns:a="http://schemas.xmlsoap.org/ws/2004/08/addressing">http://schemas.xmlsoap.org/ws/2005/04/discovery/Probe</w:Action>
 </e:Header>
 <e:Body>
  <d:Probe>
   <d:Types>dn:NetworkVideoTransmitter</d:Types>
  </d:Probe>
 </e:Body>
</e:Envelope>`

	addr, err := net.ResolveUDPAddr("udp4", "239.255.255.250:3702")
	if err != nil {
		return nil
	}
	conn, err := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4zero, Port: 0})
	if err != nil {
		return nil
	}
	defer conn.Close()
	conn.SetDeadline(time.Now().Add(timeout))
	_, _ = conn.WriteToUDP([]byte(probe), addr)

	xaddrRe := regexp.MustCompile(`(?i)<[^>]*XAddrs[^>]*>([^<]+)<`)
	scopeRe := regexp.MustCompile(`(?i)onvif://www\.onvif\.org/name/([^<\s]+)`)
	seen := map[string]Camera{}
	buf := make([]byte, 8192)
	for {
		n, src, err := conn.ReadFromUDP(buf)
		if err != nil {
			break
		}
		body := string(buf[:n])
		xaddrs := xaddrRe.FindStringSubmatch(body)
		ip := src.IP.String()
		xaddr := ""
		if len(xaddrs) > 1 {
			xaddr = strings.Fields(xaddrs[1])[0]
			if uip := hostFromURL(xaddr); uip != "" {
				ip = uip
			}
		}
		name := ip
		if m := scopeRe.FindStringSubmatch(body); len(m) > 1 {
			name = m[1]
		}
		seen[ip] = Camera{
			IP:    ip,
			Name:  name,
			XAddr: xaddr,
			RTSP:  fmt.Sprintf("rtsp://%s:554/stream1", ip),
		}
	}
	out := make([]Camera, 0, len(seen))
	for _, cam := range seen {
		out = append(out, cam)
	}
	return out
}

func hostFromURL(raw string) string {
	raw = strings.TrimSpace(raw)
	if i := strings.Index(raw, "://"); i >= 0 {
		raw = raw[i+3:]
	}
	if i := strings.IndexAny(raw, "/:"); i >= 0 {
		return raw[:i]
	}
	return raw
}
