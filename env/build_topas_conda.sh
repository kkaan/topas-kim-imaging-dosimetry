#!/bin/bash
# Build OpenTOPAS 4.3.1 against conda-forge Geant4 11.4.3 (no Qt) on Linux or WSL.
# Tested in a 4-core Ubuntu container, 19 Dec 2026: about 15 minutes.
# Needs: git, a system cmake 3.x (GDCM 2.6.8 does not configure with cmake 4), internet.
set -e
PREFIX=${PREFIX:-$HOME/tools}
mkdir -p $PREFIX && cd $PREFIX
[ -x micromamba ] || { curl -sL -o micromamba https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-linux-64; chmod +x micromamba; }
./micromamba create -y -p $PREFIX/g4env -c conda-forge "geant4=11.4.3=noqt*" cxx-compiler make python=3.12 numpy
ENV=$PREFIX/g4env
export CC=$ENV/bin/x86_64-conda-linux-gnu-cc CXX=$ENV/bin/x86_64-conda-linux-gnu-c++
CMAKE=${CMAKE:-/usr/bin/cmake}
[ -d OpenTOPAS ] || git clone --depth 1 --branch v4.3.1 https://github.com/OpenTOPAS/OpenTOPAS.git
mkdir -p gdcm && cd gdcm && tar xzf ../OpenTOPAS/gdcm-2.6.8.tar.gz && mkdir -p build install && cd build
$CMAKE ../gdcm-2.6.8 -DGDCM_BUILD_SHARED_LIBS=ON -DGDCM_BUILD_DOCBOOK_MANPAGES:BOOL=OFF -DCMAKE_INSTALL_PREFIX=../install -DCMAKE_CXX_STANDARD=11
make -j$(nproc) install
cd $PREFIX && mkdir -p topas-build && cd topas-build
export Geant4_DIR=$ENV/lib/cmake/Geant4 GDCM_DIR=$PREFIX/gdcm/install/lib/gdcm-2.6
$CMAKE ../OpenTOPAS -DCMAKE_INSTALL_PREFIX=../topas-install -DTOPAS_USE_QT=OFF -DCMAKE_PREFIX_PATH=$ENV
make -j$(nproc) install
# conda-forge names the data folders without the G4 prefix; TOPAS wants the Geant4 names.
mkdir -p $PREFIX/g4data && cd $PREFIX/g4data
$ENV/bin/geant4-config --datasets | while read name var path; do b=$(basename $path); src=$ENV/share/Geant4/data/${b#G4}; [ -d "$src" ] || src=$ENV/share/Geant4/data/$b; ln -sfn "$src" "$b"; done
cat > $PREFIX/topas.sh <<EOT
#!/bin/bash
export TOPAS_G4_DATA_DIR=$PREFIX/g4data
export LD_LIBRARY_PATH=$PREFIX/topas-install/lib:$PREFIX/gdcm/install/lib:$ENV/lib:\$LD_LIBRARY_PATH
exec $PREFIX/topas-install/bin/topas "\$@"
EOT
chmod +x $PREFIX/topas.sh
echo "done: run TOPAS with $PREFIX/topas.sh <parameter file>"
