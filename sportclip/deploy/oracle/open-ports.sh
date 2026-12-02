#!/bin/sh
set -e
# Oracle Ubuntu images REJECT inbound except SSH unless rules sit above the reject.
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
iptables -I INPUT 6 -m state --state NEW -p tcp --dport 8080 -j ACCEPT
iptables -I INPUT 6 -m state --state NEW -p udp --dport 8890 -j ACCEPT
if command -v netfilter-persistent >/dev/null 2>&1; then
  netfilter-persistent save
elif command -v iptables-save >/dev/null 2>&1; then
  iptables-save > /etc/iptables/rules.v4
fi
echo "opened 80,443,8080/tcp and 8890/udp"
