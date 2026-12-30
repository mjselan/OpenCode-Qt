// Component script for the macOS <APP_BUNDLE_ID> package.
// The app bundle is extracted by IFW's default operations; macOS has no
// Start Menu shortcut operation. Add bundle/document-type registration in
// the deployment script if the app needs it.

function Component()
{
}

Component.prototype.createOperations = function()
{
    // Extract the .app bundle and create the IFW maintenance tool.
    component.createOperations();
}
