# reconcile.py: compares the devices seen on the network to the documented asset list 
import csv # basically pythons built in csv reader 

# First six char (OUI) = who made the net card 
VENDORS = {"080027": "VirtualBox VM", "005056": "VMware VM", "B827EB": "Raspberry Pi", "001EC9": "Dell"}

def clean(mac):  # makes every MAC look the same so two files can be compared
    # strip spaces, uppercase it, then delete colons, hyphens and dots
    return mac.strip().upper().replace(":", "").replace("-", "").replace(".", "")
    
def load(filename):  # reads one CSV file into a dictionary keyed by the clean MAC
    devices = {}  # start with an empty dictionary
    with open(filename, newline="", encoding="utf-8-sig") as f:  # open it, skip Excel's hidden marker
        for row in csv.DictReader(f):  # each row comes back as {"column name": value}
            devices[clean(row["mac"])] = row  # file the whole row under its clean MAC
    return devices  # hand the finished dictionary back
    
detected = load("detected.csv")  # what is actually on the network (ARP table or DHCP leases)
documented = load("documented.csv")  # what the asset inventory says we own

matched, renamed, undocumented, not_seen = [], [], [], []  # four empty result lists

for mac, seen in detected.items():  # go through every device seen on the network
    if mac not in documented:  # no asset record has this MAC
        undocumented.append(seen)  # unknown device: find an owner or pull it
    elif seen["hostname"].lower() != documented[mac]["hostname"].lower():  # known MAC, different name
        renamed.append((seen, documented[mac]))  # keep both rows so we can show the difference
    else:  # MAC and hostname both line up
        matched.append(documented[mac])  # the record is accurate
        
for mac, doc in documented.items():  # now go through every documented asset
    if mac not in detected:  # it never showed up on the network
        not_seen.append(doc)  # offline, moved, retired, or the record is wrong
        
for mac, doc in documented.items():  # now go through every documented asset
    if mac not in detected:  # it never showed up on the network
        not_seen.append(doc)  # offline, moved, retired, or the record is wrong
        
print(f"\nMATCHED ({len(matched)})")  # section header with a count
for d in matched:  # one line per accurate record
    print(f"  {d['asset_tag']}  {d['hostname']}  owner: {d['owner']}  location: {d['location']}")

print(f"\nSAME MAC, DIFFERENT HOSTNAME ({len(renamed)})")  # section header with a count
for seen, doc in renamed:  # one line per renamed device, showing both names
    print(f"  {doc['asset_tag']}  documented as {doc['hostname']}, seen as {seen['hostname']} at {seen['ip']}")

print(f"\nON THE NETWORK, NOT DOCUMENTED ({len(undocumented)})")  # section header with a count
for s in undocumented:  # one line per unknown device
    maker = VENDORS.get(clean(s["mac"])[:6], "unknown maker")  # look up the first 6 characters
    print(f"  {s['ip']}  {s['mac']}  {s['hostname']}  ({maker})")

print(f"\nDOCUMENTED, NOT SEEN ({len(not_seen)})")  # section header with a count
for d in not_seen:  # one line per missing asset
    print(f"  {d['asset_tag']}  {d['hostname']}  owner: {d['owner']}  location: {d['location']}")
