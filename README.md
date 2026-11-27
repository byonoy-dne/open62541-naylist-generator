# open62541 nay-list generator

Generates the blacklist ("nay list") for open62541's nodeset compiler: every node of the
dependency nodesets (namespace zero, DI, AMB, Machinery, ...) that neither the application
nodesets, your keep files nor the open62541 server itself need. On an ESP32 the list decides
whether a LADS server fits: with it, namespace zero shrinks to about a quarter.

Standard library only (Python 3.8+), so a build's own interpreter runs it.

## What is kept

Seeds:

- every node of the application nodesets (`full`),
- the nodes named in keep files (`-k`): what your firmware uses at run time but no nodeset
  references, e.g. DI's DeviceSet,
- with `--open62541 <source tree>`: the NS0 nodes open62541's server sources name
  (`UA_NS0ID_*`), skipping code under `#if` blocks of options given as off (`-D UA_ENABLE_X=OFF`)
  and nodes the server names only to delete them. Options not given count as compiled in.
  `--not-seeds <file>` names NS0 nodes the sources use only as identifiers (1.5's certificate
  group ids, for instance), which then are not seeds.
- with `--all-refs` / `--all-data`: every reference type / data type.

From each kept node it follows:

- every hierarchical parent, so no kept node is orphaned, and through HasSubtype the supertypes,
- non-hierarchical forward references (type definition, modelling rule, interfaces, ...) and
  every reference type in use,
- the DataType of variables and variable types, and the field types of data types,
- of a type or an instance declaration: its instance declarations; with `--prune-optional`,
  Optional ones only when a keep file names them,
- of a plain instance: its properties (method arguments, EnumStrings, ...), not its components.

Encoding objects and the deprecated dictionary descriptions are left out unless `--encodings`:
open62541 decodes with its compiled type tables.

The generator fails (exit 2) on a keep entry no nodeset has and (exit 3) on a kept node whose
parents are all listed.

## Command line

```
generate_naylist.py Opc.Ua.LADS.NodeSet2.xml \
    -d Opc.Ua.AMB.NodeSet2.xml -d Opc.Ua.DI.NodeSet2.xml \
    -d Opc.Ua.Machinery.NodeSet2.xml -d Opc.Ua.NodeSet2.xml \
    -k keep.txt --open62541 path/to/open62541 -D UA_ENABLE_PUBSUB=OFF \
    --all-refs --all-data -o naylist.txt -v
```

Keep files hold one node id per line with namespaces by URI, `#` starts a comment:

```
i=885                                       # Range, for EURange
ns=http://opcfoundation.org/UA/DI/;i=5001   # DeviceSet, devices are created under it
```

## CMake

```cmake
include(path/to/open62541-nay-list-generator/cmake/naylist.cmake)
naylist_generate(OUTPUT ${CMAKE_BINARY_DIR}/naylist.txt
                 FULL ${app_nodesets}
                 DEPENDENCIES ${ns0} ${di} ${amb} ${machinery}
                 KEEP ${CMAKE_SOURCE_DIR}/keep.txt
                 OPEN62541 ${open62541_source_dir}
                 DEFINES UA_ENABLE_PUBSUB=OFF UA_ENABLE_HISTORIZING=OFF
                 ALL_REFS ALL_DATA)
```

It runs at configure time and reconfigures when an input changes. Pass the result to the
nodeset compiler's `--blacklist`, and for namespace zero to `UA_FILE_NS0_BLACKLIST` (1.3) or
`UA_NS0_BLACKLIST` (1.5).

The list only fits the exact nodeset files it was generated from: generate it in the build,
from the files the build uses, instead of checking one in.

## The nodeset compiler patch

`fix-blacklist-ns-resolution.patch` makes the nodeset compiler resolve `ns=<URI>;...` blacklist
entries to the right namespace. Still needed as of open62541 1.5.10.

## Tests

```
python3 -m unittest discover -s tests
```

## License

Mozilla Public License 2.0 (`LICENSE`), the same as open62541.
