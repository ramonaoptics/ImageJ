// Run through the real Fiji launcher: opens a Zstandard stack with File>Open.
path = getArgument();
open(path);
getDimensions(width, height, channels, slices, frames);
Stack.setChannel(2);
print("RESULT " + width + "x" + height + " channels=" + channels + " label=" + getInfo("slice.label"));
