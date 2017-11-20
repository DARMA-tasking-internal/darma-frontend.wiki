## `initial_access`

`AccessHandle<T>` and `AccessHandleCollection<T>` objects are lightweight wrappers around the actual data structure of interest having type `T`. These objects are created indirectly when functions `initial_access` for `AccessHandle<T>` and `initial_access_collection` for `AccessHandleCollection<T>` are called. The function `initial_access` is defined in [darma/interface/app/initial_access.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/interface/app/initial_access.h) and its signature is:

````
    template <
       typename T, typename.. TraitsFlags,
       typename.. KeyExprParts
    >
    auto
    initial_access(
       KeyExprParts&&.. parts
    )
````

This function takes a variadic pack of arguments that is used to create a `types::key_t` object. If no argument is provided to `initial_access`, a default-constructed key is used. The key object so created is then used to create a `VariableHandle<T>` object, which in turn is used to create the `Use` object to be assigned to the final `AccessHandle<T>` object constructed by `initial_access`. The `Use` object is created with `Modify` scheduling permissions and `None` immediate permissions, and its coherence mode is initially set to `Sequential`. Note that this object is wrapped around a `UseHolder` object. The `VariableHandle<T>` and the `Use` objects so created are then used to create the final `AccessHandle<T>` object returned by `initial_access`. 

## `initial_access_collection`

`initial_access_collection` is a function used to create an object of type `AccessHandleCollection<T>`. This function is defined in [darma/impl/task_collection/access_handle_collection.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/access_handle_collection.h) and is signature is:

````
    template <typename T, typename... TraitFlags, typename... Args>
    auto initial_access_collection(Args&&... args)
````

In contrast to `initial_access`, `initial_access_collection` takes a keyword argument named `index_range`. Apart from this difference, the two functions are quite similar to each other. As for `initial_access`, `initial_access_collection` creates a `types::key_t` object that is then used to create a `VariableHandle<T>` object, which in turn is used to create an `UnmappedUseCollection` object (wrapped around a `UseHolder` object) with `Modify` scheduling permissions and `None` immediate permissions, and with coherence mode initially set to `Sequential`. The `VariableHandle<T>` and the `UnmappedUseCollection` objects so created are used to create the final `AccessHandleCollection<T>` object returned by `initial_access_collection`.

## The traits class

`AccessHandle` and `AccessHandleCollection` are template classes. `AccessHandle`, whose definition is in [darma/interface/app/access_handle.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/interface/app/access_handle.h), takes two template parameters, `T` and `Traits`. As mentioned in the previous paragraphs, `T` is the type of the data structure of interest wrapped by the access handle. `Traits`, which has been omitted in previous mentions of `AccessHandle` objects for simplicity, is a traits class that encapsulates various information regarding the underlying access handle into a type. These information are packed into four sub-traits classes (`access_handle_permissions_traits`, `access_handle_collection_capture_traits`, `access_handle_semantic_traits` and `access_handle_allocation_traits`) and include:

* scheduling and immediate permissions;
* access handle semantics, including whether the access handle is copy assignable, can be published, or could be outermost scope;
* access handle allocator type.

`AccessHandleCollection`, defined in [darma/impl/task_collection/access_handle_collection.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/access_handle_collection.h), takes an additional template parameter on top of `Traits`, `IndexRangeT`, corresponding to an index range type. The template class `Traits` to be used with `AccessHandleCollection` objects is defined in [darma/impl/task_collection/access_handle_collection_traits.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task_collection/access_handle_collection_traits.h). Similarly to the traits class to be used with `AccessHandle` objects, this class is built on three sub-traits classes: `access_handle_permission_traits`, `access_handle_allocation_traits` and `ahc::semantic_traits`. `ahc::semantic_traits` extends `access_handle_semantic_traits` by encapsulating two additional information, e.g.  whether the `AccessHandleCollection` is in an outer task and whether is mapped.