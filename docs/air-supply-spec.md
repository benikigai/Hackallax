# Air supply spec

Source: hackathon organizer, Discord post (Sat 12:25 PM) plus a verbal update on the afternoon of 2026-12-05. Transcribed from the team's Notion page "Air supply spec".

Design every air-motor number against this. It supersedes the older assumptions in `handoff/turbine-cfd/README.md` (175 psig inlet, 0.65 kg/s phase-1 mass flow).

## Supply chain, tank to motor

| Stage | Spec |
|---|---|
| Compressor | DeWalt, 15 gal tank, 225 psi max, 5.0 SCFM at 90 psi, 1.6 HP |
| Tank charge | About 200 psi |
| Regulator | Constant 110 psi (organizers, verbal, Dec 5 afternoon). The 12:25 PM Discord post said 120 psi |
| Hose | 25 ft, 1/4 in polyurethane. Husky 1000 055 180, rated 300 psi. An Interstate Pneumatics 1/4 in PU hose (200 psi) is also at the compressor; confirm which one is used for the official run |
| Into our motor | 1/4 in NPT fitting. Our part needs a female 1/4 in NPT port |

## Design parameters

| Parameter | Value | Status |
|---|---|---|
| Regulated supply pressure | 110 psig (124.7 psia, 0.860 MPa abs) | Given (verbal); earlier post said 120 psig |
| Tank volume | 15 gal (56.8 L) | Given |
| Tank charge pressure | ~200 psig | Given |
| Exhaust pressure | Atmosphere (14.7 psia) | Given |
| Air temperature | Room temperature (293 K assumed) | Assumed |
| Run duration | ~30 s | From the organizer's blowdown video length |
| Usable stored air, 200 -> 110 psig | ~0.42 kg | Estimate |
| Mean mass flow if spent over 30 s | ~14 g/s, plus a little compressor refill | Estimate |
| Ideal isentropic work, 110 psig -> atmosphere | ~135 kJ/kg | Estimate |
| Ideal power ceiling at 10 g/s | ~1.35 kW | Estimate |
| Compressor refill | 5.0 SCFM at 90 psi | Given |
| Hose | 25 ft x 1/4 in ID polyurethane | Given |
| Inlet port on our part | Female 1/4 in NPT | Given |

## Still to measure

- **Mass flow through the hose alone.** The organizer posted a ~30 s video of a hose-only blowdown. Read the gauges against time in that video to back out a roughly constant mass flow. That is the ceiling our motor can use.
- **Pressure at the hose exit under flow.** 25 ft of 1/4 in hose will drop a lot of the 110 psi when flowing. The nozzle has to be sized for the pressure that actually arrives.

## Back-of-envelope (estimates, verify)

- Air stored between 200 and 110 psi in 15 gal: about 0.42 kg. If the regulator holds 110 psi the whole run, that is the most we can spend in 30 s (about 14 g/s), plus a little from the compressor refilling.
- Ideal isentropic work expanding from 110 psig to atmosphere at room temperature: about 135 kJ per kg of air.
- So at 10 g/s, the ideal ceiling is about 1.35 kW. Real motors get a fraction of that; hose losses cut it further.
- Design implication: the hose likely sets the flow, so match nozzle throat area to the measured mass flow, not to 110 psi.

## Photos and references

Compressor gauges, Husky hose label and the DeWalt performance label are in the Discord post. The DeWalt manual and the hose-only blowdown video are on the Notion page "Test Stand Information".
