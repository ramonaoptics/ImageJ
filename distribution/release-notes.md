An unofficial build of [Fiji](https://fiji.sc/) with two additions to ImageJ:

- **Zstandard TIFFs open directly** with ImageJ's own reader ([imagej/ImageJ#299](https://github.com/imagej/ImageJ/pull/299))
- **Compressed stacks keep their slice labels, ROI, overlay and properties**, as uncompressed ones do ([imagej/ImageJ#300](https://github.com/imagej/ImageJ/pull/300))

It leaves out the FlowJ plugin (FlowJ, SurfaceJ, VolumeJ and Volume Reconstructor), which gets in the way of other plugins that we use. An empty file, `plugins/FlowJ_-0.0.0-disabled.jar`, takes its place, and updating does not bring the plugin back.

## Download

| | x64 (Intel, AMD) | arm64 (Apple silicon, ARM) |
|---|---|---|
| Windows | `fiji-@VERSION@-windows-x64.zip` | `fiji-@VERSION@-windows-arm64.zip` |
| macOS | `fiji-@VERSION@-macos-x64.zip` | `fiji-@VERSION@-macos-arm64.zip` |
| Linux | `fiji-@VERSION@-linux-x64.zip` | `fiji-@VERSION@-linux-arm64.zip` |

Unzip it somewhere you can write to, such as your home folder, and start Fiji. Java is included.

**Already have Fiji?** In *Help > Update...*, choose *Manage Update Sites*, add a site named `Ramona Optics` with the URL `https://ramonaoptics.github.io/ImageJ/`, and apply the changes.

Fiji's updater works as usual: everything except `ij.jar`, `WELCOME.md` and the FlowJ plugin still comes from the Fiji developers.

## Source and credits

Fiji and ImageJ are the work of [their authors and communities](https://imagej.net/people/). Everything except `ij.jar`, `WELCOME.md` and the left-out FlowJ plugin is taken unchanged from the official Fiji download; its source is available from the [Fiji](https://github.com/fiji), [ImageJ](https://github.com/imagej) and [SciJava](https://github.com/scijava) projects. The source of `ij.jar` is this repository at this tag.
