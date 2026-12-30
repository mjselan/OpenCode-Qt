// Component script for the Linux <APP_BUNDLE_ID> package.
// The payload is extracted by IFW's default operations; this script ensures
// the binary is executable and registers a desktop entry so the app shows
// up in GNOME/KDE launchers. All operations are transactional, so uninstall
// removes the desktop entry together with the files.

function Component()
{
}

Component.prototype.createOperations = function()
{
    // Default operations: extract files, write maintenance tool, etc.
    component.createOperations();

    // Note: systemInfo.productType is the distro ID here (QSysInfo favors
    // "ubuntu", "debian", ... on Linux), so discriminate on the kernel.
    if (systemInfo.kernelType === "linux") {
        // The execute bit can be lost when the package archive is created
        // on some systems; make the launch deterministic. The wrapper and
        // the real binary are both covered.
        component.addOperation("Execute",
            "chmod", "+x", "@TargetDir@/<APP_BINARY>",
            "@TargetDir@/<APP_BINARY>.bin");

        // Launcher entry in the user's applications directory. Icon points
        // at the staged PNG inside the install dir, so no hicolor install
        // or gtk-update-icon-cache step is needed.
        component.addOperation("CreateDesktopEntry",
            "@HomeDir@/.local/share/applications/<APP_BINARY>.desktop",
            "Type=Application\n" +
            "Name=<APP_NAME>\n" +
            "GenericName=<APP_DISPLAY_NAME>\n" +
            "Comment=<APP_DISPLAY_NAME>\n" +
            "Exec=@TargetDir@/<APP_BINARY> %F\n" +
            "Icon=@TargetDir@/<APP_BINARY>.png\n" +
            "Terminal=false\n" +
            "Categories=Development;Utility;\n" +
            "StartupWMClass=<APP_BINARY>\n" +
            "Keywords=qt;\n");
    }
}
