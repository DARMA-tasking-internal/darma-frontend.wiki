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

As mentioned in the previous section, `create_concurrent_work` creates an object of type `TaskCollectionImpl`, whose definition is in [darma/impl/task_collection/task_collection.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/task_collection.h). This structure takes two template arguments, `Functor` and `IndexRangeT`, and a variadic pack of template arguments, `Args`. `Functor` is the type of the functor to be executed, while `IndexRangeT` is an index range type. The types of `Args` are not deduced directly from the arguments passed to `create_concurrent_work`: rather, they are computed from these types using meta-function `_get_storage_arg_helper`, defined in [darma/impl/task_collection/impl/argument_to_tc_storage.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/impl/argument_to_tc_storage.h). This meta-function is also a functor and provides the following functionalities:

* given the input type of one of the argument passed to `create_concurrent_work`, it computes a new type that will be used to stored the argument of `create_concurrent_work` in `TaskCollectionImpl` within a tuple object;
* when invoked as a functor for each of the input arguments passed to `create_concurrent_work`, it captures the object and adds the use of the captured object to the list of dependencies of `TaskCollectionImpl`.

Since the types of the arguments stored by `TaskCollectionImpl` differs from those passed to `create_concurrent_work`, to create an object of type `TaskCollectionImpl`, it is necessary to first compute the new arguments types. This is done using meta-function `make_task_collection_impl_t`, defined in [darma/impl/task_collection/task_collection.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/task_collection.h). This meta-function takes as input `Functor`, `IndexRangeT` and `Args`, that is the type parameters used / deduced in instantiating `create_concurrent_work`, and returns the following type:

     TaskCollectionImpl<Functor, IndexRangeT, ArgsN..>

where `ArgsN` are the types computed by `_get_storage_arg_helper` for each `Args` type. Once `TaskCollectionImpl<Functor, IndexRangeT, ArgsN..>` has been computed, an object of this type is created. The constructor of this object type takes an object of type `IndexRangeT` and a variadic pack of arguments. The object of type `IndexRangeT` is used to initialize the member variable `collection_range_`, while the variadic pack of arguments is stored as a tuple in the member variable `args_stored_`. The details of this operation will be provided in the following sections.

### Type transformations triggered by `create_concurrent_work`

It has been mentioned that the types of the arguments passed to `create_concurrent_work` differ from the types of the arguments used to instantiate objects of type `TaskCollectionImpl`. These type transformations are done using meta-function `_get_storage_arg_helper`. This meta-function is specialized to handle the following input type arguments:

* `AccessHandle`;
* `MappedHandleCollection`;
* `AccessHandleCollection`;
* Types not listed above.

We now consider each case separately in more details. The specialization for arguments of type `AccessHandle` is used only if the `AccessHandle` object has been captured as a shared read, e.g. `CollectionCaptureMode` in the `collection_capture_traits` of the `AccessHandle` differs from `NoCollectionCapture`: if this condition is not satisfied, the unspecialized version of the meta-function is used. The output type of the meta-function is the original `AccessHandle` type with `AccessHandlePermissions::Read` static immediate permissions, and `AccessHandlePermissions::Read` (`AccessHandlePermissions::None`) static scheduling permissions if the decayed type of the argument expected by the functor is (is not) `AccessHandle`. The specialization for `MappedHandleCollection` is trivial, since the output type is equal to the decayed input type. Next, we consider the specialization for `AccessHandleCollection`. For this case, the meta-function checks whether mapping is needed or not for `AccessHandleCollection`: in general, mapping is needed if the required immediate permissions associated with the parameter expected by the functor object differs from `AccessHandlePermissions::None`. If mapping is required, the return type of the meta-function is `MappedHandleCollection` with a default `CompositeMapping` between the handle and task index ranges, and `UnmappedHandleCollection` otherwise. Finally, for arguments of different types, the output type is the decayed input type.

### Dependency capture in `create_concurrent_work`

The dependency capture in `create_concurrent_work` occurs when, once the exact type of `TaskCollectionImpl` has been computed, its constructor is invoked. The constructor takes as input an object of type `IndexRangeT` (the index range type used to instantiate `TaskCollectionImpl`) and the remaining arguments used to originally invoke `create_concurrent_work`. These extra arguments are stored in the member variable `stored_args_` as a tuple. To be precise, the arguments are not stored as they are: rather, each of them, together with the newly created `TaskCollectionImpl` object, is passed as an argument to functor `_get_storage_arg_helper`. As already discussed in the previous section, this functor is specialized for different types of the input argument. The details of the various implementations are not discussed here and the interested reader is encouraged to look at [darma/impl/task_collection/impl/argument_to_tc_storage.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/impl/argument_to_tc_storage.h) for further details. We note, however, that dependency capture is handled in this stage by calling function `make_captured_use_holder` to create the use object to be associated with the captured object stored in `stored_args_`.

  