
# Capture mechanism in Darma
## Introduction 

This document provides a detailed description of the capture mechanism in Darma. It focuses on the sequence of actions triggered when `create_work` is called. The discussion presented in the following paragraphs focuses on the functor variant of `create_work`, although details of the Lambda variant will also be provided. The function `create_work` is declared in *darma/interface/app/create\_work.h* and its definition is provided in *darma/impl/create\_work/create\_work.h*. The signature of this function is:

````
template <
   typename Functor=detail::_create_work_uses_lambda_tag, 
   typename... Args
> 
void create_work(Args&&... args)
````

Here, \verb+_create_work_uses_lambda_tag+ is an empty type used for tag dispatching. If no \verb+Functor+ type is specified, it is assumed that \verb+create_work+ has been invoked for a $\lambda$ task. \verb+create_work+ simply creates an instance of \verb+_create_work_impl+, a \verb+struct+ in namespace \verb+detail+ that implements \verb+create_work+, by forwarding its arguments. Darma provides two specialization of \verb+_create_work_impl+, one for functor tasks, the other for $\lambda$ tasks. These are defined in the following files respectively:

\begin{itemize}
  \item [-] {\it{darma/impl/create\_work/create\_work\_functor.h}};
  \item [-] {\it{darma/impl/create\_work/create\_work\_lambda.h}}.
\end{itemize}
\verb+_create_work_impl+ simply calls its method \verb+void _impl+. Within this method, a pointer to the running task from which \verb+create_work+ was invoked is invoked. This pointer is stored on the stack as \verb+parent_task+. A unique pointer to an object of type \verb+FunctorTask+ is then created by invoking its constructor with the pointer to the running task \verb+parent_task+ and the pack of arguments used to call \verb+create_work+ as arguments. The arguments pack is forwarded as a tuple object. Once created, the task object is registered with the runtime using move semantics and \verb+_impl+ (and therefore \verb+create_work+) returns. It worths noting that \verb+FunctorTask+ is created using the meta-function \verb+_functor_task_with_args_metafunction+. This meta-function takes as type argument a functor type \verb+Functor+ and the types \verb+AllArgs...+ of all the pack arguments of \verb+create_work+. It returns a type \verb+FunctorTask+ that is instantiated with the type of the functor and the types of the arguments that are accepted by the functor. 

\subsection*{Actions triggered by the creation of the {\texttt{FunctorTask}} object}

\verb+FunctorTask+ is a templated class (the template arguments being the functor class \verb+Functor+ and ) that inherits from two base classes: \verb+FunctorCapturer+, which inherits from \verb+FunctorCaptureSetupHelper+, and \verb+TaskBase+. The definition of \verb+FunctorTask+ can be found in {\it{darma/impl/task/functor\_task.h}}. The inheritance from \verb+TaskBase+ is not a direct one: this is however an implementation detail and is not critical to understand the capture mechanism. Both \verb+FunctorTask+ and \verb+FunctorCapturer+ are templated on the functor type and on the types of the functor arguments. The constructor of \verb+FunctorTask+ invoked in \verb+_create_work_impl::_impl+ is used to construct the base objects of its parent classes. The constructor of \verb+FunctorCapturer+ has the following signature:

\begin{verbatim}
template <
   typename CaptureManagerT,
   typename... ArgsDeduced
>
FunctorCapturer(
  TaskBase* running_task,
  CaptureManagerT* capture_manager,
  ArgsDeduced&7... args_deduced)
\end{verbatim}
and is called by passing the currently running task as \verb+running_task+, the created \verb+FunctorTask+ as \verb+capture_manager+ (observation: a \verb+FunctorTask+ object is also a \verb+CaptureManager+ object), and the tuple of arguments taken by the functor that was specified when \verb+create_work+ was first invoked. The constructor of \verb+FunctorCapturer+ calls the constructor of its based class \verb+FunctorCaptureSetupHelper+ and initializes its member \verb+stored_args_+ to be equal to the tuple of arguments provided as input to the constructor. This is a critical part of the code, since it will trigger the copy constructor of the \verb+AccessHandle+ objects passed to \verb+create_work+, which in turns will start the capture mechanism. The constructor of \verb+FunctorCaptureSetupHelper+ takes as inputs the currently running task \verb+running_task+ (e.g. the task within which \verb+create_work+ was invoked) and the current capture context \verb+current_capture_context+ (e.g. the \verb+FunctorTask+ just created) and calls its method \verb+pre_capture_setup+. This method sets member \verb+current_create_work_context+ of \verb+running_task+ to \verb+current_capture_context+ and then checks that the member \verb+uses_to_unmark_already_captured+ is empty. The meaning of this check will become clearer in the next paragraphs. For the moment being, it suffices to say that, during the capture, each processed use is marked and inserted in the container of uses to unmark. Once the capture is completed, the uses are unmarked and the container is cleared. \\

\noindent
Setting \verb+current_create_work_context+ on the parent task of the currently created task is critical to distinguish between a capture context and a copy construct context. As it will be shown in the following, once capturing is complete, \verb+current_create_work_context+ is set to \verb+nullptr+. Each time the copy constructor of an \verb+AccessHandle+ object is called, the currently running task is retrieved, and a check on its member \verb+current_create_work_context+ is performed. If \verb+current_create_work_context+ is not set, then the copy constructor behaves as a normal copy constructor: if it set, then it triggers the capture mechanism.\\

\subsection*{Actions triggered by the copy constructor of {\texttt{AccessHandle}} objects}

The copy constructor of \verb+AccessHandle+ calls function \verb+handle_copy_construct+ of its base class \verb+CopyCapturedObject+ (this class using the CRTP as it is templated on the \verb+AccessHandle+ object itself) passing the \verb+AccessHandle+ used to invoke the copy constructor as argument. The definition of \verb+handle_copy_construct+ is given in file {\it{darma/impl/access\_handle/copy\_captured\_object.h}}. This function does the following:

\begin{itemize}
  \item [-] it gets a pointer to the currently running task from the backend and store it on the stack in \verb+running_task+;
  \item [-] it sets member capturing\_task of the \verb+AccessHandle+ being constructed to be equal to the \verb+current_create_work_context+ of \verb+running_task+. This member was set during the call to \verb+pre_capture_setup+ described in the previous paragraphs;
  \item [-] if \verb+current_create_work_context+ is not set, it means that the copy constructor was not invoked within a capture context: as such, we must simply create a copy of the access handle. In this case, member \verb+prev_copied_from_+ is set to point to the source \verb+AccessHandle+. Control is then returned to the copy constructor and the returned value is a pair of boolean variables specifying that no capture was done and that the access handle passed as argument was valid;
  \item [-] if \verb+current_create_work_context+ is set, then the copy constructor was invoked within a capture context. At this point, we check whether the capturing task is performing or not a double copy capture (this is possible only if a $\lambda$ task is created since the member variable of the capturing task specifying whether we are doing a double capture is by default false and is set to true only when a $\lambda$ task is created);
  \item [-] functions \verb+prepare_for_capture+ and \verb+report_capture+ of the \verb+AccessHandle+ class are invoked in sequence. The first function takes as argument a constant pointer to the source \verb+AccessHandle+ (here source means the \verb+AccessHandle+ from which we are copying), the second function the source \verb+AccessHandle+ and a pointer to the capturing task (i.e. the newly created task).
\end{itemize}
The signature of \verb+prepare_for_capture+ is:

\begin{verbatim}
template <
   typename CompatibleAccessHandleT
>
void prepare_for_capture(
   CompatibleAccessHandleT const& copied_from
)
\end{verbatim}
and is definition can be found in {\it{darma/interface/app/access\_handle.h}}. This function set members \verb+var_handle_base_+ and \verb+other_private_members_+ to be equal to those of the source access handle and then calls method \verb+_mark_static_capture_flags+ with the source access handle as argument. \verb+_mark_static_capture_flags+ is used to modify member \verb+captured_as+ of the source access handle. \verb+captured_as+ is a union type of \verb+CapturedObjectBase+ and is used to store information about how the source access handle was captured. For more details, the relevant source file to look at is {\it{darma/impl/create\_work/capture\_permissions.h}}.\\

\noindent
Once \verb+preapare_for_capture+ has completed, \verb+report_capture+ is called. This function is also defined in {\it{darma/interface/app/access\_handle.h}}. It performs the following operations:

\begin{itemize}
  \item [-] invoke \verb+do_capture+ on the capturing task (i.e. the task created by the call to \verb+create_work+), with the destination (e.g. the access handle that has been constructed by the call to the copy constructor) and source access handles as arguments;
  \item [-] set member \verb+already_captured+ of the current use base of the source access handle to true;
  \item [-] insert this use base into the container of uses to unmark at the end of the capture of the capturing task.
\end{itemize}
As it will become clearer in the following paragraph, marking the use base is important to avoid capturing a use more than once. This is achieved by short-circuiting the capture process during the call to function \verb+do_capture+.

\subsection*{The function \texttt{do\_capture}}

\verb+do_capture+ is defined in file \texttt{darma/impl/task/task\_do\_capture.impl.h}. Its signature is given below:

\begin{verbatim}
inline void TaskBase::do_capture(
   AccessHandleBase& captured,
   AccessHandleBase const& source_and_continuing
)
\end{verbatim}
\verb+do_capture+ first calls \verb+do_capture_checks+ with the source access handle as argument. \verb+do_capture_checks+ checks whether the use base of the source access handle has already been captured. If so, it further checks that aliasing is allowed for the task and the specific source access handle and, if so, returns true. If aliasing is not allowed and the use base of the source access handle has already been captured, a static failure will be triggered. If the use base has not been captured yet, \verb+do_capture_checks+ returns false. Depending on the return value of \verb+do_capture_checks+, \verb+do_capture+ is either short-circuited (\verb+do_capture_checks+ true, e.g. the use was already captured and there is no need to capture it again) or not. If the use has not been captured yet, \verb+do_capture+ accesses a private method of \verb+CopyCapturedObject+ implemented by \verb+AccessHandle+, \verb+get_captured_description+, using a same-name static function of friend class \verb+CapturedObjectAttorney+. This function returns a unique pointer to an object of type \verb+CaptureDescriptionBase+ (note: \verb+get_capture_description+ returns a pointer to a derived class of \verb+CaptureDescriptionBase+, \verb+AccessHandleCaptureDescription+), which encapsulates information about the scheduling and immediate permissions, as well the source and captured access handles. The definition of \verb+get_capture_description+ can be found in {\it{darma/impl/access\_handle/access\_handle\_capture\_description.h}}. Once the pointer to the \verb+CaptureDescriptionBase+ object has been returned, its method \verb+invoke_capture+ is called with the capturing task as argument. This function make a use holder from the source one and assigns it to the captured access handle, then adds it as a dependency of the capturing task.\\

\noindent
This completes the capture mechanism for one access handle. At this point, \verb+do_capture+ returns, \verb+already_captured+ of the use base of the source handle is set to true and is also inserted in the container of the uses to unmark. The capture is then repeated for the other access handles. Once all inputs have been processed, \verb+post_capture_cleanup+ is called. This function simply unmark all the uses previously inserted in the container and finally clear the container.


\end{document}