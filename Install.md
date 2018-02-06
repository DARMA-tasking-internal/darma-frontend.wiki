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
[DARMA Spack](git@github.com:DARMA-tasking/darma-spack.git)

They will also soon be added into the main Spack repo itself, but this is pending.
