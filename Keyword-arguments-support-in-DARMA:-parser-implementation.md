## Introduction

This wiki is a companion of [Keyword arguments support in DARMA: parser description](https://github.com/DARMA-tasking/darma-frontend/wiki/Keyword-arguments-support-in-DARMA:-parser-description) and provides a detailed description of the classes that implement the keyword arguments parser in DARMA. 

## Struct `kwarg_parser`

`kwarg_parser` is a class defined in [darma/impl/keyword_arguments/parse.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/keyword_arguments/parse.h) that is templated on a variadic pack of `descriptions`. A `description` can be interpreted as the specification of the positional and keyword arguments of the callable invoked by the parser. `kwarg_parser` provides two kinds of functionalities:

  * verify that the input arguments comply with one of the specified descriptions;
  * parse the input arguments and use them to invoke a given callable. 

The mechanism to check whether the input arguments comply with one of the specified descriptions is based on SFINAE and operates at compile time. The check is performed using meta-function `static_assert_valid_invocation`. The input types of this meta-function are the input arguments used to invoke the parser. The meta-function does not have an output type: it simply elicits a static failure of the compilation process if no `description` is found that matches the types of the input arguments. The check consists in calling meta-function `_overload_description_maybe_variadic<bool, ArgumentDescriptions...>::is_valid_for_args` with arguments corresponding to the input arguments passed to the parser for each of the descriptions used to create the parser. `is_valid_for_args`, in turn, is simply an alias for `_overload_desc_is_valid_impl`:

```c++
template <typename... Args>
using _helper = _impl::_overload_desc_is_valid_impl<
  _make_args_with_indices<tinympl::vector<Args...>>,
  _make_args_with_indices<_required_arg_descs>,
  _make_args_with_indices<_optional_arg_descs, _required_arg_descs::size>,
  AllowVariadics
>;

template <typename... Args>
using is_valid_for_args = typename _helper<Args...>::type;
```

Here, `_make_args_with_indices` is a local meta-function that returns a static vector of `arg_with_index` types, e.g. a type that wraps the argument type and a corresponding index. `_make_args_with_indices` takes as input a static vector of types and an optional offset to use in computing the indexes of the types. 

`_overload_desc_is_valid_impl` is a `struct` that is templated on four types:

 * a static vector of the arguments used to invoke the parser;
 * a static vector of the required arguments descriptions specified in one of the description used to instantiate the parser;
 * a static vector of the optional arguments descriptions specified in one of the description used to instantiate the parser;
 * a boolean flag indicating whether variadic arguments are allowed or not for one of the description used to instantiate the parser.

To ease the discussion, it is convenient to think of `_overload_desc_is_valid_impl` as a struct that is templated on one of the `description` used to instantiate the parser. This `struct` provides two main functionalities:

 * check that the arguments used to invoke the parser comply with a specified description;
 * extract the arguments used in invoking the parser. This is done when the parser invokes its associated callable.

In this section, we will focus on the first functionality. A detailed description of the second functionality will be provided in the next paragraphs. The check on the arguments passed to the parser being compliant with a specified `description` of what the arguments should be is entirely based on a meta-programming logic and consists of the following checks:

 * all the required keywords have been given as input arguments;
 * no keyword argument is specified twice;
 * no keyword argument is specified before the last positional argument;
 * only keyword arguments specified in the description are passed;
 * the number of positional arguments does not exceed the number of specified positional arguments, assuming variadic arguments are not allowed;
 * variadic arguments are present only if have been allowed;
 * all positional arguments are convertible;
 * all required keyword arguments are convertible;
 * all given optional keyword arguments are convertible.

We now examine the notion of an argument being convertible. Consider an argument description pair (`descpair`) for a keyword argument, and let `argpair` be the corresponding input parameter for that keyword argument. To check whether this parameter is compatible with the specified argument description, the meta-function `argument_is_compatible` of the argument description is used. The behavior of `argument_is_compatible` depends on the specific argument description considered. For simplicity, we will consider here the case of a `keyword_only_argument`, for which `argument_is_compatible` calls meta-function `_argument_description_base<ParameterType>::_type_is_compatible` with the type of the argument assigned to the keyword as template parameter. `_type_is_compatible` will return `std::true_type` in the following cases:

 * `ParameterType` has been specified as `deduced_parameter`;
 * `ParameterType` has been specified as `converted_parameter`;
 * `ParameterType` and the type of the argument assigned to the keyword are convertible;

There is also a fourth case that is not straightforward to describe and will be ignored for the moment being.
