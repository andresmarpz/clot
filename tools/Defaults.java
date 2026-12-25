import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.SharedConstants;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.block.Block;

/**
 * Asks the game itself for the properties of every block and their defaults, and writes src/game/defaults.blood with
 * them. No game window: java -cp MINECRAFT.jar;ITS_LIBRARIES Defaults.java src/game/defaults.blood
 */
public final class Defaults {
	private Defaults() {}

	public static void main(String[] args) throws Exception {
		SharedConstants.tryDetectVersion();
		Bootstrap.bootStrap();
		// The blocks of each set of properties.
		Map<String, List<String>> by = new TreeMap<>();
		for (Block block : BuiltInRegistries.BLOCK) {
			String state = block.defaultBlockState().toString();
			int open = state.indexOf('[');
			if (open < 0) continue;
			String[] props = state.substring(open + 1, state.length() - 1).split(",");
			java.util.Arrays.sort(props);
			String id = BuiltInRegistries.BLOCK.getKey(block).getPath();
			by.computeIfAbsent(String.join(",", props), k -> new ArrayList<>()).add(id);
		}
		String version = SharedConstants.getCurrentVersion().name();
		try (PrintStream out = new PrintStream(args[0], StandardCharsets.UTF_8)) {
			out.print("/// The properties of every block that has some, with the game's defaults, for " + version + ". Made by\n");
			out.print("/// `tools/Defaults.java`, which asks the game itself: not to be changed by hand.\n");
			out.print("namespace clot.defaults\n\n");
			out.print("/// A line with = names properties, and the lines below it the blocks that have just these.\n");
			out.print("const TABLE: str = \"\"\"\n");
			for (var e : by.entrySet()) {
				out.print("    =" + e.getKey() + "\n");
				e.getValue().sort(null);
				StringBuilder line = new StringBuilder();
				for (String id : e.getValue()) {
					if (line.length() > 0 && line.length() + id.length() + 1 > 116) {
						out.print("    " + line + "\n");
						line.setLength(0);
					}
					if (line.length() > 0) line.append(' ');
					line.append(id);
				}
				out.print("    " + line + "\n");
			}
			out.print("    \"\"\"\n\n");
			out.print("""
				/// The properties of a block as `axis=y,waterlogged=false`. None for a block without any, and for one that the
				/// game doesn't have.
				pub fn of(id: str) -> Option<str> {
				    // One search for the name: this is asked for every state of a palette.
				    let text: [u8] = TABLE
				    let from: u64 = 0
				    while true {
				        let hit: Option<u64> = try TABLE.find_from(id, from)
				        let .Some(at) = hit else { break }
				        let end = at + id.len()
				        from = end
				        if at == 0 || text[at - 1] != ' ' && text[at - 1] != '\\n' || end < text.len() && text[end] != ' ' && text[end] != '\\n' { continue }
				        let head = TABLE[..at].rfind("\\n=") ?? 0
				        let start = if text[head] == '=' { head + 1 } else { head + 2 }
				        return .Some(TABLE[start..TABLE.find_from("\\n", start) ?? start].clone())
				    }
				    .None
				}

				/// All blocks that have properties.
				pub fn blocks() -> Vec<str> {
				    let out: Vec<str> = []
				    for line in TABLE.lines() {
				        if line.starts_with("=") { continue }
				        for name in line.split(" ") { if name.len() > 0 { out.push(name.clone()) } }
				    }
				    out
				}

				/// A state with every property of its block: what it leaves out gets the game's default, as the game reads it.
				/// What it says stays, and a block that isn't known here stays as it is.
				pub fn complete(text: str) -> str {
				    let s = clot.state.parse(text)
				    let .Some(all) = of(s.id) else { return s.text() }
				    for p in clot.state.parse("x[$all]").props {
				        if s.value(p.0) is .None { s.set(p.0, p.1) }
				    }
				    s.text()
				}
				""");
		}
		System.exit(0);
	}
}
