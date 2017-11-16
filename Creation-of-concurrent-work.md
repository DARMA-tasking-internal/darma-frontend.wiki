## `create_concurrent_work`

### Introduction

Concurrent work in DARMA is created using function `create_concurrent_work`, defined in [darma/impl/task_collection/create_concurrent_work.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/create_concurrent_work.h). The signature of this function is:

    template <typename Functor, typename... Args>
    void create_concurrent_work(Args&&... args)

Here, the template parameters are a functor type and a pack of parameters corresponding to the types of the functor arguments. `create_concurrent_work` takes two keyword arguments: one, `index_range`, is required, the other, `name`, is optional. To parse the arguments passed to `create_concurrent_work`, a keyword argument parser object of type `kwarg_parser<variadic_positional_overload_description<..>>` is used. Since one of the keyword arguments is optional, the parser object is initialized with a default generator and a converter. The default generator calls `darma_runtime::make_key()` to generate the `name` argument. Upon invocation, the parser object creates an object of type `TaskCollectionImpl` and registers it with the backend through the following function calls:

     auto* backend_runtime = abstract::backend::get_backend_runtime();
     backend_runtime->register_task_collection(std::move(task_collection);

where `task_collection` is the created `TaskCollectionImpl` object. The details on how this object is created are provided in the following sections.

### The `TaskCollectionImpl` object

As mentioned in the previous section, `create_concurrent_work` creates an object of type `TaskCollectionImpl`, whose definition is given in [darma/impl/task_collection/task_collection.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/task_collection.h). This structure takes two template arguments, `Functor` and `IndexRangeT`, and a variadic pack of template arguments, `Args`. `Functor` is the type of the functor to be executed, while `IndexRangeT` is an index range type. The types of `Args` are not deduced directly from the arguments passed to `create_concurrent_work`: rather, they are computed from these types using meta-function `_get_storage_arg_helper`, defined in [darma/impl/task_collection/impl/argument_to_tc_storage.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/impl/argument_to_tc_storage.h). This meta-function is also a functor and provides the following functionalities:

* given the input type of one of the argument passed to `create_concurrent_work`, it computes a new type that will be used to stored the argument of `create_concurrent_work` in `TaskCollectionImpl` within a tuple object;
* when invoked as a functor for each of the input arguments passed to `create_concurrent_work`, it captures the object and adds the use of the captured object to the list of dependencies of `TaskCollectionImpl`.

 
  
 