cd "$(dirname "$0")/.."
. /opt/openfoam14/etc/bashrc ParaView_TYPE=none
T=$(foamListTimes -latestTime 2>/dev/null | tail -1)
postProcess -latestTime -func writeCellCentres > log.cellCentres 2>&1
python3 scripts/post.py "$T"
