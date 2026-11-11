_hooks_registered = False


def register():
    global _hooks_registered
    from . import auto_load, i18n
    i18n.register()
    try:
        auto_load.register()
    except Exception:
        i18n.unregister()
        raise
    import bpy
    from .blender.properties import QCViewSettings
    bpy.types.Object.qc_settings = bpy.props.PointerProperty(type=QCViewSettings)
    from .blender.output_settings import QCOutputState
    bpy.types.Scene.qc_output = bpy.props.PointerProperty(type=QCOutputState)
    from .blender.source_browser import refresh_loaded_sources
    from .blender.ui import clear_qualifications, clear_qualification_handoffs
    from bpy.app.handlers import persistent
    from .blender.editor_ui import object_context_menu
    from .blender import asset_library, charts, fog, interaction, result_browser, localization, custom_properties, scientific_results, analysis_overlay, camera_layout
    try:
        asset_library.register()
        interaction.register_tool()
        charts.register()
        fog.register()
        result_browser.attach_properties()
        scientific_results.attach_properties()
        analysis_overlay.register()
        camera_layout.register()
        from .blender.trajectory_playback import register_playback_handlers
        register_playback_handlers()
        custom_properties.register()
        localization.register()
        bpy.app.handlers.load_post.append(refresh_loaded_sources)
        bpy.app.handlers.load_post.append(persistent(clear_qualifications))
        bpy.app.handlers.load_pre.append(persistent(clear_qualification_handoffs))
        bpy.app.handlers.save_pre.append(clear_qualification_handoffs)
        bpy.app.handlers.save_post.append(refresh_loaded_sources)
        bpy.types.VIEW3D_MT_object_context_menu.append(object_context_menu)
        bpy.types.VIEW3D_MT_object.append(object_context_menu)
        _hooks_registered = True
        bpy.app.timers.register(refresh_loaded_sources, first_interval=0)
    except Exception:
        unregister()
        raise


def unregister():
    global _hooks_registered
    from . import auto_load
    from .blender.jobs import cancel_all
    from .blender.ui import cancel_operations, clear_qualifications, clear_qualification_handoffs
    cancel_operations()
    cancel_all()
    from .blender.trajectory_playback import unregister_playback_handlers
    unregister_playback_handlers()
    clear_qualifications()
    import bpy
    from .blender.source_browser import refresh_loaded_sources, clear_source_cache
    from .blender.editor_ui import object_context_menu
    for handlers in (bpy.app.handlers.load_post, bpy.app.handlers.save_post):
        if refresh_loaded_sources in handlers:
            handlers.remove(refresh_loaded_sources)
    if clear_qualifications in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(clear_qualifications)
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.save_pre):
        if clear_qualification_handoffs in handlers:
            handlers.remove(clear_qualification_handoffs)
    if bpy.app.timers.is_registered(refresh_loaded_sources):
        bpy.app.timers.unregister(refresh_loaded_sources)
    if _hooks_registered:
        bpy.types.VIEW3D_MT_object_context_menu.remove(object_context_menu)
        bpy.types.VIEW3D_MT_object.remove(object_context_menu)
        _hooks_registered = False
    from .blender import asset_library, charts, fog, interaction, result_browser, localization, custom_properties, scientific_results, analysis_overlay, camera_layout
    localization.unregister()
    custom_properties.unregister()
    result_browser.detach_properties()
    camera_layout.unregister()
    analysis_overlay.unregister()
    scientific_results.detach_properties()
    charts.unregister()
    fog.unregister()
    interaction.unregister_tool()
    asset_library.unregister()
    clear_source_cache()
    if hasattr(bpy.types.Object, 'qc_settings'):
        del bpy.types.Object.qc_settings
    if hasattr(bpy.types.Scene, 'qc_output'):
        del bpy.types.Scene.qc_output
    auto_load.unregister()
    from . import i18n
    i18n.unregister()
