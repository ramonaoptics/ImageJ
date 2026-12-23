import java.io.File;

import net.imagej.updater.util.UpdaterUtil;

/** Prints the checksum that Fiji's updater uses to identify a jar. */
public class JarDigest {

	public static void main(String[] args) throws Exception {
		System.out.println(UpdaterUtil.getJarDigest(new File(args[0])));
	}
}
