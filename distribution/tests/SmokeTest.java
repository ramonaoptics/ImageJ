import ij.IJ;
import ij.ImagePlus;
import ij.ImageStack;
import ij.io.Opener;

import java.io.File;
import java.util.Arrays;

/**
 * Opens each compressed TIFF in a directory with ImageJ's own reader and checks
 * that pixels, dimensions and slice labels match the uncompressed copy.
 *
 * Usage: java -cp "Fiji/jars/*" SmokeTest.java distribution/tests/data
 */
public class SmokeTest {

	static int failures;

	public static void main(String[] args) {
		File[] files = new File(args[0]).listFiles((d, n) -> n.endsWith(".tif"));
		Arrays.sort(files);
		System.out.println("ImageJ " + IJ.getVersion());
		int compared = 0;
		for (File f : files) {
			String name = f.getName();
			if (name.endsWith("_none.tif")) continue;
			File reference = new File(f.getParent(),
				name.substring(0, name.indexOf('_')) + "_none.tif");
			compared++;
			try {
				compare(name, open(reference), open(f));
			} catch (Throwable t) {
				fail(name, t.toString());
			}
		}
		if (compared == 0) fail("setup", "no test images found");
		System.out.println(compared + " images compared, " + failures + " failures");
		System.exit(failures == 0 ? 0 : 1);
	}

	static ImagePlus open(File f) {
		ImagePlus imp = new Opener().openTiff(f.getParent() + File.separator, f.getName());
		if (imp == null) throw new IllegalStateException("could not open " + f.getName());
		return imp;
	}

	static void compare(String name, ImagePlus expected, ImagePlus actual) {
		int before = failures;
		if (!Arrays.equals(expected.getDimensions(), actual.getDimensions()))
			fail(name, "dimensions " + Arrays.toString(actual.getDimensions())
				+ ", expected " + Arrays.toString(expected.getDimensions()));
		ImageStack e = expected.getStack(), a = actual.getStack();
		for (int i = 1; i <= Math.min(e.size(), a.size()); i++) {
			if (!Arrays.deepEquals(new Object[] {e.getPixels(i)}, new Object[] {a.getPixels(i)}))
				fail(name, "pixels differ in slice " + i);
			String label = e.getSliceLabel(i);
			if (e.size() > 1 && label == null)
				fail(name, "reference image has no slice labels");
			if (e.size() > 1 && !String.valueOf(label).equals(a.getSliceLabel(i)))
				fail(name, "slice " + i + " label is " + a.getSliceLabel(i) + ", expected " + label);
		}
		if (failures == before) System.out.println("ok    " + name);
	}

	static void fail(String name, String message) {
		failures++;
		System.out.println("FAIL  " + name + ": " + message);
	}
}
