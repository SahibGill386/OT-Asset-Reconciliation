# OT Asset Reconciliation

A small Python script that compares what's actually on the network to what the asset inventory says we own, and flags every mismatch.

In OT and lab environments you can't protect a device you don't know exists, so the first step is an accurate inventory. The problem is the inventory and the network never quite agree. This script finds the gaps.

## What it does

It reads two CSV files:

- `detected.csv`: devices seen on the network. In real life this comes from a DHCP lease table, a firewall or router ARP table, or a switch MAC table.
- `documented.csv`: the asset inventory (asset tag, MAC, hostname, owner, location).

It cleans every MAC into one format (Linux, Windows and Cisco all write them differently), matches the two files on MAC, and sorts every device into 4 lists:

| List | What it means | What I'd do about it |
|---|---|---|
| Matched | MAC and hostname both line up | Nothing, the record is accurate |
| Same MAC, different hostname | Same device, new name, usually a reimage or rename | Check the change was approved, then fix the record |
| On the network, not documented | Unknown device | Find where it's plugged in and who owns it, then document it or quarantine it |
| Documented, not seen | In the inventory but not on the network | Check it physically: off, moved, retired, or the record is wrong |

For undocumented devices it also looks up the maker from the first 6 characters of the MAC (the OUI).

## Why passive data and not a scan

Some older instruments and controllers misbehave or crash when they get scanned, and in a lab a crashed instrument can ruin a running experiment. So this works from data the network already collects (ARP, DHCP, switch tables) instead of running nmap across the lab. Active scans should only happen with the owner's OK and in a maintenance window.

## How to run it

Standard library only, nothing to install.

```
python3 reconcile.py
```

## Sample data

The two Kali rows are VMs from my OPNsense lab. The rest are made up lab gear: a liquid handler, a plate reader, an instrument PC that got reimaged, and a Raspberry Pi nobody claimed. The MAC formats are mixed between the files on purpose to test the cleanup.

## Sample output

```
MATCHED (3)
  LAB-0001  kali-client  owner: IT (Sahib)  location: Lab LAN
  LAB-0002  kali-dmz  owner: IT (Sahib)  location: Lab DMZ
  LAB-0101  lh-01  owner: Automation Engineering  location: Bay 2 liquid handler

SAME MAC, DIFFERENT HOSTNAME (1)
  LAB-0103  documented as ipc-01, seen as DESKTOP-7Q2M4LK at 192.168.10.23

ON THE NETWORK, NOT DOCUMENTED (1)
  192.168.10.77  b8:27:eb:4c:91:d2  raspberrypi  (Raspberry Pi)

DOCUMENTED, NOT SEEN (1)
  LAB-0102  pr-01  owner: Assay Team  location: Bay 2 plate reader
```

## Run 2: real data from my own firewall

The sample data above is mostly made up, so I ran it again on my own lab. The files are in `real-run/`.

- `arp.txt`: the ARP table from my OPNsense firewall (`arp -an`)
- `detected.csv`: just the IPs and MACs from that table
- `documented.csv`: my inventory, the 5 network ports on my 3 VMs

The first try was wrong. It said nothing matched and 5 devices were renamed. ARP doesn't have hostnames, so the script was comparing a blank name to the name in my inventory. I changed it to only compare names when there is one.

| | Matched | Renamed | Undocumented | Not seen |
|---|---|---|---|---|
| Before | 0 | 5 | 1 | 0 |
| After | 5 | 0 | 1 | 0 |

The undocumented one is VirtualBox's own router. I recognized its MAC from a packet capture I did earlier, where it was the next hop for my pings.

My Kali client also got a new IP since the sample data (.179 to .180) and it still matched, because the script goes by MAC.

To run it:

```
cd real-run
python3 ../reconcile.py
```

## Limits

- MACs can be spoofed.
- ARP has no hostnames, so with ARP data alone it cannot tell if a device was renamed. That needs DHCP leases or something else with names.
- An ARP table only sees networks the firewall sits on directly. A device behind another router shows up with the router's MAC.
- A device that's powered off during the export looks missing.
- Some devices randomize their MAC, and a replaced network card changes it.
- If the same MAC shows up twice in one file, the last row wins.

## What I'd add next

- Write the 4 lists out to a CSV report
- Pull DHCP leases from the OPNsense API on a schedule
- Use the full IEEE OUI list instead of a few hardcoded makers
- Flag the opposite case too: same hostname, different MAC
