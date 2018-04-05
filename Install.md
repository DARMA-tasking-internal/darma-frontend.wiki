The frontend install is very simple. Except for unit tests (which are optional), you only need to install the header library for use in the other DARMA components. While the DARMA frontend provides the programming model (and is what applications actually interact with), the frontend always has to be coupled with a DARMA-compliant backend.  Frontend installation of headers, though, comes first.

Compiler versions supported are GCC >= 5, Clang >= 3.6, and ICC >= 18. The only important CMake flags are:

````
cmake ${source_dir} \
 -DCMAKE_INSTALL_PREFIX=... \
 -DCMAKE_CXX_COMPILER=...
````

after which you can type

````
$ make install
````

Spack packages are also in development in the darma-spack repository, which you can access here: 
[DARMA Spack](https://github.com/DARMA-tasking/darma-spack)

They will also soon be added into the main Spack repo itself, but this is pending.

# Using with DARMA backends and apps
DARMA is currently intended to be used with a CMake build system. 
For autoconf or other build systems, DARMA will soon export PkgConfig files.
For CMake, DARMA backends are required to export a single package and library - both called darma.
A project's CMakeLists.txt should therefore look like:
````
find_package(darma)
target_link_libraries(myproj darma)
````
When configuring your DARMA application, you should only be required to add
````
-Ddarma_DIR=path_to_darma/cmake
````
The darma backend package is required correctly use transitive dependencies for both regular and header-only libraries.All header files and external libraries required for including and linking the DARMA application must be automatically configured with CMake through the line
````
target_link_libraries(myproj darma)
````
DARMA backends are required to provide CMake variables DARMA_CXX_COMPILER and DARMA_CXX_FLAGS. Each DARMA application is encouraged to include the following after find_package in their CMakeLists.txt:
````
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} ${DARMA_CXX_FLAGS}")
set(CMAKE_CXX_COMPILER "${DARMA_CXX_COMPILER}")
````
