// Component script for com.mjselan.jsoneditor.
// Adds Start Menu shortcuts on install; IFW removes them again on uninstall
// because CreateShortcut operations are transactional.
// Add project-specific file-type registrations here if the app needs them.

function Component()
{
}

Component.prototype.createOperations = function()
{
    // Default operations: extract files, write maintenance tool, etc.
    component.createOperations();

    if (systemInfo.productType === "windows") {
        var appExe = "@TargetDir@/jsoneditor.exe";

        // Application shortcut in Start Menu
        component.addOperation("CreateShortcut",
            appExe,
            "@StartMenuDir@/JsonEditor.lnk",
            "iconPath=" + appExe,
            "iconId=0",
            "workingDirectory=@TargetDir@");

        // Maintenance tool shortcut
        var maint = "@TargetDir@/maintenancetool.exe";
        component.addOperation("CreateShortcut",
            maint,
            "@StartMenuDir@/Uninstall JsonEditor.lnk",
            "iconPath=" + maint,
            "iconId=0",
            "workingDirectory=@TargetDir@");
    }
}
