### `create_work_if`

## Introduction

DARMA allows to create deferred work that is executed only if certain conditions are met. Such construct is equivalent to `if-then-else` statements in a generic programming language. Conditional concurrent work is created by calling function `create_work_if`, which is defined in [darma/interface/app/create_work_if.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/interface/app/create_work_if.h). The signature of this function is:

     template <typename Functor = meta::nonesuch, typename... Args>
     auto create_work_if(Args&& ... args);

`create_work_if` can be invoked using either a functor or a lambda. When a functor is used, its type should be explicitly specified. The call to `create_work_if` creates and returns an object of type `_create_work_if_helper`. This is a templated structure that is specialized for functors and lambdas. The two specializations are defined in [darma/impl/create_work/create_if_then_functor.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/create_work/create_if_then_functor.h) and [darma/impl/create_work/create_if_then_lambda.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/create_work/create_if_then_lambda.h) respectively. This object is created by simply forwarding `args`, the variadic pack of arguments used to invoke `create_work_if`. A detailed description of `_create_work_if_helper` is provided in the following sections. For the sake of simplicity, the subsequent discussion will focus on the functor version. Before continuing, it is worth noting that `create_work_if` is used to specify the conditions to check in deciding whether to perform deferred work or not. The deferred work to be executed if such conditions are satisfied should be specified by calling method `then_` on the object returned by `create_work_if`. Calls to `create_work_if` should have the following appearance:

     create_work_if<FunctorType_If>(args_if...).then_<FunctorType_Then>(args_then...);

Similarly to an `if-then-else` statement, an `else` condition can also be specified by invoking `else_` on the object returned by the call to `then_`.

## The `_create_work_if_helper` struct

`_create_work_if_helper` is a templated struct that is specialized for functors and lambdas. This struct has the following public members:

    static constexpr auto is_lambda_callable;
    std::tuple<Args&&...> args_fwd_tup;   

where `is_lambda_callable` is set to `false` (`true`) for the functor (lambda) case, and `args_fwd_tup` stores the arguments used to invoke `create_work_if`. The constructor of `_create_work_if_helper`, which is invoked by `create_work_if`, simply initializes `args_fwd_tup` using perfect forwarding. `_create_work_if_helper` also has a templated member function `then_`. The signature of this function is:

    template<typename ThenFunctor=meta::nonesuch, typename... ThenArgs>
    auto then_(ThenArgs&&... args) &&

As mentioned in the previous section, `then_<FunctorType_Then>` is used to specify the deferred work to be executed should the conditions specified in the `if` section of the `create_work_if` construct be satisfied. `then_` takes as input a variadic pack of arguments, corresponding to the arguments passed to the functor associated with the `then` section of the construct. This function creates an object of type `_create_work_then_helper` by perfect forwarding its input arguments and returns the object so created. As it will become clearer in the following paragraphs, this object is responsible for triggering the capture mechanism  , should a `else_` clause not be provided, or to allow the specification of such clause.