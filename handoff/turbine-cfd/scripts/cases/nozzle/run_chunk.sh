cd "$(dirname "$0")"; . /opt/openfoam14/etc/bashrc ParaView_TYPE=none
S=$(date +%s); mpirun --oversubscribe --bind-to none -np 4 foamRun -parallel >> log.foamRun2 2>&1
echo $(( $(date +%s)-S )) > chunk_wall.txt
