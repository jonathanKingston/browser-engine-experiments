**Treat the debugger's global as not a secure context.** Defining an interface that needs a secure context crashed there, because the global has no settings object.
