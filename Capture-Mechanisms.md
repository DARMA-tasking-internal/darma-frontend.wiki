
# Capture mechanism in DARMA
## Introduction 

This document provides a detailed description of the capture mechanism in DARMA. 
It focuses on the sequence of actions triggered when `create_work` is called. 
The discussion presented in the following paragraphs focuses on the functor 
variant of `create_work`, although details of the Lambda variant will also be 
provided. The function `create_work` is declared in 
[darma/interface/app/create_work.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/interface/app/create_work.h) 
and its definition is provided in 
[darma/impl/create_work/create_work.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/create_work/create_work.h). 
The signature of this function is:

```c++
template <
   typename Functor=detail::_create_work_uses_lambda_tag, typename... Args
> 
void create_work(Args&&... args)
```

Here, `_create_work_uses_lambda_tag` is an empty type used for tag dispatching. 
If no `Functor` type is specified, it is assumed that `create_work` has been 
invoked from a Lambda task. `create_work` simply creates an instance of 
`_create_work_impl`, a struct in `namespace detail` that implements 
`create_work` by forwarding its arguments. DARMA provides two specializations of 
`_create_work_impl`:
* Functor tasks: 
  [darma/impl/create_work/create_work_functor.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/create_work/create_work_functor.h)
* Labmda tasks: 
  [darma/impl/create_work/create_work_lambda.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/create_work/create_work_lambda.h)

`_create_work_impl` simply calls its method `void _impl`. Within this method, a 
pointer to the running task from which `create_work` was invoked is obtained as 
`parent_task = get_running_task()` . A unique pointer to an object of type 
`FunctorTask` is then created by invoking its constructor with arguments the 
`parent_task` pointer and the pack of arguments originally passed to 
`create_work` (The arguments pack is forwarded as a tuple object rather than 
directly with `std::forward`). Once created, the task object is registered with 
the runtime using move semantics and `create_work` returns. It is worth noting 
that `FunctorTask` is created using the meta-function 
`_functor_task_with_args_metafunction`. This meta-function takes as type 
argument a functor type `Functor` and the types `AllArgs...` of all the pack 
arguments of `create_work`. It returns a type `FunctorTask` that is instantiated 
with the type of the functor and the types of the arguments that are accepted by 
the functor. 


## Actions triggered by the creation of the `FunctorTask` object

`FunctorTask` is a templated class (the template arguments being the functor 
class `Functor` and argument pack) that inherits from two base classes: 
`FunctorCapturer` (which itself inherits from `FunctorCaptureSetupHelper`) and 
`TaskBase`. The definition of `FunctorTask` can be found in 
[darma/impl/task/functor_task.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task/functor_task.h). 
Both `FunctorTask` and `FunctorCapturer` are templated on the functor type and 
on the types of the functor arguments. The constructor of `FunctorTask` invoked 
in `_create_work_impl::_impl` is used to construct the base objects of its parent 
classes. The constructor of `FunctorCapturer` has the following signature:


```c++
template <
   typename CaptureManagerT,
   typename... ArgsDeduced
>
FunctorCapturer(
  TaskBase* running_task,
  CaptureManagerT* capture_manager,
  ArgsDeduced&&... args_deduced)
```

and is called by passing the currently running task as `running_task`, the 
created `FunctorTask` as `capture_manager` (a `FunctorTask` object is also a 
`CaptureManager` object), and the tuple of arguments taken by the functor that 
was specified when `create_work` was first invoked. The constructor of 
`FunctorCapturer` calls the constructor of its based class 
`FunctorCaptureSetupHelper` and initializes its member `stored_args_` to be 
equal to the tuple of arguments provided as input to the constructor. This is a 
critical part of the code since it will trigger the copy constructor of the 
`AccessHandle` objects passed to `create_work`, which in turns will start the 
capture mechanism. 

The constructor of `FunctorCaptureSetupHelper` takes as inputs the currently 
running task `running_task` and the current capture context 
`current_capture_context` (i.e the `FunctorTask` just created) and calls its 
method `pre_capture_setup`. This method sets member 
`current_create_work_context` of `running_task` to `current_capture_context` and 
then checks that the member `uses_to_unmark_already_captured` is empty. The 
meaning of this check will become clearer in the next paragraphs. For the moment 
being, it suffices to say that, during the capture, each processed use is marked 
and inserted in the container of uses to unmark. Once the capture is completed, 
the uses are unmarked and the container is cleared.

Setting `current_create_work_context` on the parent task of the currently 
created task is critical to distinguish between a capture context and a copy 
construct context. As it will be shown in the following, once capturing is 
complete, `current_create_work_context` is set to `nullptr`. Each time the copy 
constructor of an `AccessHandle` object is called, the currently running task is 
retrieved and a check on its member `current_create_work_context` is performed. 
If `current_create_work_context` is not set, then the copy constructor behaves 
as a normal copy constructor. If non-null, then it triggers the capture 
mechanism.

## Actions triggered by the copy constructor of `AccessHandle` objects

The copy constructor of `AccessHandle` calls the function 
`handle_copy_construct` of its base class `CopyCapturedObject` (this class uses 
CRTP as it is templated on the `AccessHandle` object itself) passing the 
`AccessHandle` used to invoke the copy constructor as argument. The definition 
of `handle_copy_construct` is given in the file 
[darma/impl/access_handle/copy_captured_object.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/access_handle/copy_captured_object.h). 
This function does the following:

* it gets a pointer to the currently running task from the backend and store it 
  on the stack in `running_task`;
* it sets member `capturing_task` of the `AccessHandle` being constructed to be 
  equal to the `current_create_work_context` of `running_task` (though 
  `capturing_task` isn't currently used anywhere). This member was set during 
  the call to `pre_capture_setup` described in the previous paragraphs;
* if `current_create_work_context` is not set, it means that the copy 
  constructor was not invoked within a capture context: as such, we must simply 
  create a copy of the access handle. In this case, member `prev_copied_from_` 
  is set to point to the source `AccessHandle`. Control is then returned to the 
  copy constructor and the returned value is a pair of boolean variables 
  specifying that no capture was done and that the access handle passed as 
  argument was valid;
* if `current_create_work_context` is set, then the copy constructor was invoked 
  within a capture context. At this point, we check whether the capturing task 
  is performing or not a double copy capture (this is possible only if a Lambda 
  task is created since the member variable of the capturing task specifying 
  whether we are doing a double capture is by default false and is set to true 
  only when a Lambda task is created);
* functions `prepare_for_capture` and `report_capture` of the `AccessHandle` 
  class are invoked in sequence. The first function takes as argument a constant 
  pointer to the source `AccessHandle` (here source means the `AccessHandle` 
  from which we are copying), the second function the source `AccessHandle` and 
  a pointer to the capturing task (i.e. the newly created task).

The signature of `prepare_for_capture` is:

```c++
template <
   typename CompatibleAccessHandleT
>
void prepare_for_capture(
   CompatibleAccessHandleT const& copied_from
)
```

and is definition can be found in 
[darma/interface/app/access_handle.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/interface/app/access_handle.h). 
This function set members `var_handle_base_` and `other_private_members_` to be 
equal to those of the source access handle and then calls method 
`_mark_static_capture_flags` with the source access handle as argument. 
`_mark_static_capture_flags` is used to modify member `captured_as` of the 
source access handle. `captured_as` is a union type of `CapturedObjectBase` and 
is used to store information about how the source access handle was captured. 
For more details, the relevant source file to look at is 
[darma/impl/create_work/capture_permissions.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/create_work/capture_permissions.h).

Once `prepare_for_capture` has completed, `report_capture` is called. This 
function is also defined in 
[darma/interface/app/access_handle.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/interface/app/access_handle.h). 
It performs the following operations:


* invoke `do_capture` on the capturing task (i.e. the task created by the call 
  to `create_work`), with the destination (e.g. the access handle that has been 
  constructed by the call to the copy constructor) and source access handles as 
  arguments;
* set member `already_captured` of the current use base of the source access 
  handle to true;
* insert this use base into the container of uses to unmark at the end of the 
  capture of the capturing task.

As it will become clearer in the following paragraph, marking the use base is 
important to avoid capturing a use more than once. This is achieved by 
short-circuiting the capture process during the call to function `do_capture`.

## The function `do_capture`

`do_capture` is defined in file 
[darma/impl/task/task_do_capture.impl.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/task/task_do_capture.impl.h). 
Its signature is given below:

```c++
inline void TaskBase::do_capture(
   AccessHandleBase& captured,
   AccessHandleBase const& source_and_continuing
)
```

`do_capture` first calls `do_capture_checks` with the source access handle as 
argument. `do_capture_checks` checks whether the use base of the source access 
handle has already been captured. If so, it further checks that aliasing is 
allowed for the task and the specific source access handle and, if so, returns 
true. If aliasing is not allowed and the use base of the source access handle 
has already been captured, a static failure will be triggered. If the use base 
has not been captured yet, `do_capture_checks` returns false. Depending on the 
return value of `do_capture_checks`, `do_capture` is either short-circuited 
`do_capture_checks` true, e.g. the use was already captured and there is no need 
to capture it again) or not. If the use has not been captured yet, `do_capture` 
accesses a private method of `CopyCapturedObject` implemented by `AccessHandle`, 
`get_captured_description`, using a same-name static function of friend class 
`CapturedObjectAttorney`. This function returns a unique pointer to an object of 
type `CaptureDescriptionBase` (note: `get_capture_description` returns a pointer 
to a derived class of `CaptureDescriptionBase`, 
`AccessHandleCaptureDescription`), which encapsulates information about the 
scheduling and immediate permissions, as well the source and captured access 
handles. The definition of `get_capture_description` can be found in 
[darma/impl/access_handle/access_handle_capture_description.h](https://github.com/DARMA-tasking/darma-frontend/blob/0.5-devel/src/include/darma/impl/access_handle/access_handle_capture_description.h). 
Once the pointer to the `CaptureDescriptionBase` object has been returned, its 
method `invoke_capture` is called with the capturing task as argument. This 
function make a use holder from the source one and assigns it to the captured 
access handle, then adds it as a dependency of the capturing task.


This completes the capture mechanism for one access handle. At this point, 
`do_capture` returns, `already_captured` of the use base of the source handle is 
set to true and is also inserted in the container of the uses to unmark. The 
capture is then repeated for the other access handles. Once all inputs have been 
processed, `post_capture_cleanup` is called. This function simply unmark all the 
uses previously inserted in the container and finally clear the container.


