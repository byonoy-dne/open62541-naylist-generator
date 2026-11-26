# naylist_generate(OUTPUT <file>
#                  FULL <nodeset.xml>...            application nodesets, kept completely
#                  DEPENDENCIES <nodeset.xml>...    nodesets whose unused nodes are listed
#                  [KEEP <file>...]                 node ids to keep, one per line
#                  [OPEN62541 <dir>]                keep the NS0 nodes open62541's server sources name
#                  [DEFINES <UA_ENABLE_X=ON|OFF>...] open62541 build options, for OPEN62541
#                  [NOT_SEEDS <file>...]            NS0 ids the sources name only as identifiers
#                  [ALL_REFS] [ALL_DATA] [PRUNE_OPTIONAL] [ENCODINGS]
#                  [PYTHON <interpreter>])
#
# Runs generate_naylist.py at configure time, so the blacklist exists before any target that
# uses it, and makes CMake reconfigure when an input changes. Fails the configure step when the
# generator fails (unknown keep entries, orphaned nodes).

set(NAYLIST_GENERATOR "${CMAKE_CURRENT_LIST_DIR}/../generate_naylist.py" CACHE INTERNAL "")

function(naylist_generate)
    cmake_parse_arguments(NL "ALL_REFS;ALL_DATA;PRUNE_OPTIONAL;ENCODINGS" "OUTPUT;OPEN62541;PYTHON"
                          "FULL;DEPENDENCIES;KEEP;DEFINES;NOT_SEEDS" ${ARGN})
    if(NOT NL_OUTPUT OR NOT NL_FULL OR NOT NL_DEPENDENCIES)
        message(FATAL_ERROR "naylist_generate: OUTPUT, FULL and DEPENDENCIES are required")
    endif()
    if(NOT NL_PYTHON)
        find_package(Python3 REQUIRED COMPONENTS Interpreter)
        set(NL_PYTHON "${Python3_EXECUTABLE}")
    endif()

    set(command "${NL_PYTHON}" "${NAYLIST_GENERATOR}" ${NL_FULL} -o "${NL_OUTPUT}")
    set(inputs "${NAYLIST_GENERATOR}" ${NL_FULL} ${NL_DEPENDENCIES} ${NL_KEEP})
    foreach(file IN LISTS NL_DEPENDENCIES)
        list(APPEND command -d "${file}")
    endforeach()
    foreach(file IN LISTS NL_KEEP)
        list(APPEND command -k "${file}")
    endforeach()
    if(NL_OPEN62541)
        list(APPEND command --open62541 "${NL_OPEN62541}")
        list(APPEND inputs "${NL_OPEN62541}/tools/schema/NodeIds.csv" "${NL_OPEN62541}/CMakeLists.txt")
        foreach(define IN LISTS NL_DEFINES)
            list(APPEND command -D "${define}")
        endforeach()
        foreach(file IN LISTS NL_NOT_SEEDS)
            list(APPEND command --not-seeds "${file}")
            list(APPEND inputs "${file}")
        endforeach()
    endif()
    foreach(flag ALL_REFS ALL_DATA PRUNE_OPTIONAL ENCODINGS)
        if(NL_${flag})
            string(TOLOWER "${flag}" option)
            string(REPLACE "_" "-" option "${option}")
            list(APPEND command "--${option}")
        endif()
    endforeach()

    get_filename_component(output_dir "${NL_OUTPUT}" DIRECTORY)
    file(MAKE_DIRECTORY "${output_dir}")
    execute_process(COMMAND ${command} RESULT_VARIABLE result ERROR_VARIABLE errors)
    if(NOT result EQUAL 0)
        message(FATAL_ERROR "naylist_generate failed (${result}):\n${errors}")
    endif()
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS ${inputs})
    file(STRINGS "${NL_OUTPUT}" listed)
    list(LENGTH listed count)
    message(STATUS "naylist: ${count} nodes listed in ${NL_OUTPUT}")
endfunction()
