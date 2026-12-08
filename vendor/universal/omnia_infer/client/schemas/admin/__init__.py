"""The ``/admin`` (the server's own resources) request/response shapes, one module per area.

    machine.py    CpuInfo, GpuInfo, Accelerators, ModeSupportInfo, MachineReport
    library.py    ModelModeState, LibraryModel, DiskUsage, LibraryListing, PrepareRequest,
                  FetchRequest
    engines.py    EngineModeSupport, EngineInfo
    jobs.py       Job
    settings.py   IdlePolicy, QueuePolicy, ServerSettings
    status.py     WorkerStatus, DeviceStatus, ServerStatus, WarmRequest, StopRequest
"""
