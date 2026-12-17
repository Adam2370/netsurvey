# NetSurvey field guide

How to run a survey at a client site.

## Before you go
- Authorization is covered by the signed Sora client contract. `netsurvey authorize`
  only records the job for the audit trail; it never blocks scanning.
- On the Pi: fully charged / powered, Ethernet cable, and any USB radios you own.

## At the site
1. Plug the appliance into a switch port (access port is fine; a trunk port sees more).
2. Check what's live:
   ```bash
   netsurvey doctor
   ```
3. Record the job (optional, for the report header):
   ```bash
   netsurvey authorize --client "West Grove Pizza" --site "12155 Valley View St" --contract WO-123
   ```
4. Run the survey (use sudo for OS detection + raw sockets):
   ```bash
   sudo netsurvey scan all --client "West Grove Pizza" --site "Garden Grove" --json
   ```
5. Review live:
   ```bash
   netsurvey web     # open http://<pi-ip>:8787
   ```
6. Grab the deliverables from `./netsurvey-out/`.

## Tips
- If the site has multiple VLANs, run once per subnet with `--subnet`.
- `--profile deep` adds full port range + OS detection (slower).
- Re-run later and use `netsurvey diff` to show the client what changed.
- All RF is passive. Only use `--lab` in your own lab, never on a client network.
