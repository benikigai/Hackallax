#!/bin/bash
# usage: run_case.sh CASE [NPROC] [ITER_UPWIND] [ITER_TOTAL]   (CASE already built by build_mesh.py + setup_case.py)
# runs: decomposePar, 500 its upwind (bounded), then linearUpwind to ITER_TOTAL, reconstructs latest time.
. /opt/openfoam14/etc/bashrc ParaView_TYPE=none
cd "$1" || exit 1; NP=${2:-8}; N1=${3:-500}; N2=${4:-3000}
MPI="mpirun --oversubscribe --bind-to none --mca mpi_yield_when_idle 1 -np $NP"
rm -rf processor*; decomposePar -force > log.decomposePar 2>&1
sed -i "s/^endTime .*/endTime $N1;/" system/controlDict
$MPI foamRun -parallel > log.fluid_0 2>&1
sed -i 's/div(phi,U) .*/div(phi,U) bounded Gauss linearUpwind limited;/; s/energy bounded Gauss upwind;/energy bounded Gauss linearUpwind limited;/' system/fvSchemes
sed -i "s/^endTime .*/endTime $N2;/" system/controlDict
$MPI foamRun -parallel > log.fluid_$N1 2>&1
reconstructPar -latestTime > log.reconstructPar 2>&1
