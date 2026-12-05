set -e
cd "$(dirname "$0")/.."
python3 scripts/make_geo.py "$@" > nozzle.geo 2>/dev/null
gmsh -3 nozzle.geo -o nozzle.msh -format msh2 > log.gmsh 2>&1
rm -rf constant/polyMesh
gmshToFoam nozzle.msh > log.gmshToFoam 2>&1
transformPoints "scale=(0.001 0.001 0.001)" > log.transformPoints 2>&1
