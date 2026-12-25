// 캡콤 vs SNK 2 드림캐스트판 한글 패처. 원본 GDI 는 읽기만 하고 새 폴더에 한글판 한 벌을 만든다.
// 빌드: python dreamcast/patcher/build_exe.py <track03.xdelta>
// 창 없이: Patcher.exe --cli <원본.gdi> <새 폴더>   (결과는 새 폴더 옆 <새 폴더>.log, 종료 코드 0 = 성공)
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

static class Core
{
    public const string Version = "1.2.1";
    const string SrcMd5 = "ff8e199324fc11d4f638e5c99315cdbb";
    const string OutMd5 = "ef0eb5205da315df1a45c3a37759f56c";

    // .gdi 의 트랙 줄: 번호 LBA 종류 섹터크기 파일이름(따옴표 가능) 오프셋
    static List<string[]> Tracks(string gdi)
    {
        var list = new List<string[]>();
        foreach (var line in File.ReadAllLines(gdi))
        {
            var m = Regex.Match(line, "^\\s*(\\d+)\\s+(\\d+)\\s+\\d+\\s+\\d+\\s+(?:\"([^\"]+)\"|(\\S+))\\s+\\d+\\s*$");
            if (!m.Success) continue;
            string name = m.Groups[3].Success ? m.Groups[3].Value : m.Groups[4].Value;
            if (name != Path.GetFileName(name)) throw new Exception(".gdi 안의 트랙 이름에 경로가 들어 있습니다: " + name);
            list.Add(new[] { m.Groups[2].Value, name });
        }
        return list;
    }

    static string Md5(string path)
    {
        using (var h = MD5.Create())
        using (var f = File.OpenRead(path))
            return BitConverter.ToString(h.ComputeHash(f)).Replace("-", "").ToLowerInvariant();
    }

    static void Extract(string resource, string path)
    {
        using (var s = Assembly.GetExecutingAssembly().GetManifestResourceStream(resource))
        using (var f = File.Create(path))
            s.CopyTo(f);
    }

    public static void Apply(string gdi, string outDir, Action<string> log)
    {
        if (!File.Exists(gdi) || !gdi.EndsWith(".gdi", StringComparison.OrdinalIgnoreCase))
            throw new Exception("원본의 .gdi 파일을 골라 주세요.");
        gdi = Path.GetFullPath(gdi);
        string srcDir = Path.GetDirectoryName(gdi);
        outDir = Path.GetFullPath(outDir);
        if (string.Equals(srcDir.TrimEnd('\\'), outDir.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
            throw new Exception("원본 폴더에는 만들 수 없습니다. 다른 폴더를 골라 주세요.");
        if (Directory.Exists(outDir) && Directory.GetFileSystemEntries(outDir).Length > 0)
            throw new Exception("저장 폴더가 비어 있지 않습니다. 새 폴더를 지정해 주세요.\n" + outDir);

        var tracks = Tracks(gdi);
        string data = null; long need = 0;
        foreach (var t in tracks)
        {
            string p = Path.Combine(srcDir, t[1]);
            if (!File.Exists(p)) throw new Exception("트랙 파일이 없습니다: " + t[1]);
            need += new FileInfo(p).Length;
            if (t[0] == "45000") data = t[1];
        }
        if (data == null) throw new Exception("이 .gdi 에는 45000 섹터에서 시작하는 데이터 트랙이 없습니다.");

        log("원본 확인 중: " + data);
        string md5 = Md5(Path.Combine(srcDir, data));
        if (md5 == OutMd5) throw new Exception("이미 한글 패치가 적용된 파일입니다.");
        if (md5 != SrcMd5)
            throw new Exception("지원하는 원본이 아닙니다. 일본판 v1.001 이어야 합니다.\n필요 MD5  " + SrcMd5 + "\n현재 MD5  " + md5);

        var drive = new DriveInfo(Path.GetPathRoot(outDir));
        long total = need + new FileInfo(Path.Combine(srcDir, data)).Length * 2;
        if (drive.AvailableFreeSpace < total)
            throw new Exception("디스크 공간이 부족합니다. 약 " + (total >> 20) + "MB 가 필요합니다.");

        bool made = !Directory.Exists(outDir);
        Directory.CreateDirectory(outDir);
        var created = new List<string>();
        Func<string, string> at = n => { string p = Path.Combine(outDir, n); created.Add(p); return p; };
        try
        {
            foreach (var t in tracks)
                if (t[1] != data) { log("복사: " + t[1]); File.Copy(Path.Combine(srcDir, t[1]), at(t[1])); }
            File.Copy(gdi, at(Path.GetFileName(gdi)));

            // xdelta3 는 한글 아닌 특수 문자 경로를 못 열 수 있어, 새 폴더에서 짧은 영문 이름으로 처리한다
            log("패치 적용 중... (1~2분 걸릴 수 있습니다)");
            File.Copy(Path.Combine(srcDir, data), at("_src.tmp"));
            File.SetAttributes(Path.Combine(outDir, "_src.tmp"), FileAttributes.Normal);
            Extract("xdelta3.exe", at("_xdelta3.exe"));
            Extract("patch.xdelta", at("_patch.tmp"));
            string output = at("_out.tmp");
            var psi = new ProcessStartInfo(Path.Combine(outDir, "_xdelta3.exe"), "-d -f -s _src.tmp _patch.tmp _out.tmp");
            psi.WorkingDirectory = outDir; psi.UseShellExecute = false; psi.CreateNoWindow = true; psi.RedirectStandardError = true;
            using (var pr = Process.Start(psi))
            {
                string err = pr.StandardError.ReadToEnd();
                pr.WaitForExit();
                if (pr.ExitCode != 0) throw new Exception("패치 적용 실패: " + err);
            }
            log("결과 확인 중...");
            if (Md5(output) != OutMd5) throw new Exception("결과 파일이 예상과 다릅니다.");
            File.Move(output, at(data));
            foreach (var n in new[] { "_src.tmp", "_xdelta3.exe", "_patch.tmp" }) File.Delete(Path.Combine(outDir, n));
            log("완료. 아래 파일을 에뮬레이터로 실행하세요.");
            log(Path.Combine(outDir, Path.GetFileName(gdi)));
        }
        catch
        {
            // 이번에 만든 파일만 지운다
            foreach (var p in created)
                try { if (File.Exists(p)) { File.SetAttributes(p, FileAttributes.Normal); File.Delete(p); } } catch (Exception) { }
            if (made) try { Directory.Delete(outDir); } catch (Exception) { }
            throw;
        }
    }
}

class MainForm : Form
{
    TextBox src = new TextBox(), dst = new TextBox(), log = new TextBox();
    Button pickSrc = new Button(), pickDst = new Button(), go = new Button();
    ProgressBar bar = new ProgressBar();

    public MainForm(string[] args)
    {
        Text = "캡콤 vs SNK 2 (드림캐스트) 한글 패처 v" + Core.Version;
        ClientSize = new Size(620, 400);
        Font = new Font("맑은 고딕", 9f);
        FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false;
        StartPosition = FormStartPosition.CenterScreen;
        AllowDrop = true;
        Label(12, 14, "1. 원본 게임의 .gdi 파일 (일본판 v1.001). 이 창에 끌어다 놓아도 됩니다.");
        Place(src, 12, 38, 500); Place(pickSrc, 520, 36, 88); pickSrc.Text = "찾기...";
        Label(12, 72, "2. 한글판을 만들 새 폴더 (원본은 바꾸지 않습니다)");
        Place(dst, 12, 96, 500); Place(pickDst, 520, 94, 88); pickDst.Text = "찾기...";
        go.SetBounds(12, 134, 596, 36); go.Text = "한글판 만들기"; Controls.Add(go);
        bar.SetBounds(12, 178, 596, 10); Controls.Add(bar);
        log.SetBounds(12, 196, 596, 192); log.Multiline = true; log.ReadOnly = true; log.ScrollBars = ScrollBars.Vertical; Controls.Add(log);

        pickSrc.Click += delegate
        {
            using (var d = new OpenFileDialog { Filter = "드림캐스트 GDI (*.gdi)|*.gdi" })
                if (d.ShowDialog(this) == DialogResult.OK) SetSource(d.FileName);
        };
        pickDst.Click += delegate
        {
            using (var d = new FolderBrowserDialog { Description = "이 안에 새 폴더를 만듭니다" })
                if (d.ShowDialog(this) == DialogResult.OK) dst.Text = Path.Combine(d.SelectedPath, "CvS2 (KR)");
        };
        go.Click += delegate { Start(); };
        DragEnter += (s, e) => { if (e.Data.GetDataPresent(DataFormats.FileDrop)) e.Effect = DragDropEffects.Copy; };
        DragDrop += (s, e) => SetSource(((string[])e.Data.GetData(DataFormats.FileDrop))[0]);
        if (args.Length > 0) SetSource(args[0]);
    }

    void Label(int x, int y, string text) { var l = new Label { Text = text, AutoSize = true }; l.Location = new Point(x, y); Controls.Add(l); }
    void Place(Control c, int x, int y, int w) { c.SetBounds(x, y, w, c is Button ? 28 : 24); Controls.Add(c); }

    void SetSource(string path)
    {
        if (Directory.Exists(path))
        {
            var found = Directory.GetFiles(path, "*.gdi");
            if (found.Length > 0) path = found[0];
        }
        src.Text = path;
        try
        {
            string dir = Path.GetDirectoryName(Path.GetFullPath(path));
            dst.Text = Path.Combine(Path.GetDirectoryName(dir) ?? dir, "CvS2 (KR)");
        }
        catch (Exception) { }
    }

    void Busy(bool on)
    {
        go.Enabled = pickSrc.Enabled = pickDst.Enabled = !on;
        bar.Style = on ? ProgressBarStyle.Marquee : ProgressBarStyle.Blocks;
    }

    void Start()
    {
        string a = src.Text.Trim().Trim('"'), b = dst.Text.Trim().Trim('"');
        if (a.Length == 0 || b.Length == 0) { MessageBox.Show(this, "원본 .gdi 와 저장 폴더를 지정해 주세요.", Text); return; }
        log.Clear(); Busy(true);
        var worker = new Thread(delegate()
        {
            string error = null;
            try { Core.Apply(a, b, m => BeginInvoke((Action)(() => log.AppendText(m + "\r\n")))); }
            catch (Exception e) { error = e.Message; }
            BeginInvoke((Action)(() =>
            {
                Busy(false);
                if (error != null) { log.AppendText("실패: " + error.Replace("\n", "\r\n") + "\r\n"); MessageBox.Show(this, error, Text, MessageBoxButtons.OK, MessageBoxIcon.Warning); }
                else MessageBox.Show(this, "한글판을 만들었습니다.\n" + b, Text, MessageBoxButtons.OK, MessageBoxIcon.Information);
            }));
        });
        worker.IsBackground = false;
        worker.Start();
    }
}

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length == 3 && args[0] == "--cli")
        {
            var sb = new StringBuilder();
            int code = 0;
            try { Core.Apply(args[1], args[2], m => sb.AppendLine(m)); }
            catch (Exception e) { sb.AppendLine("실패: " + e.Message); code = 1; }
            File.WriteAllText(Path.GetFullPath(args[2]).TrimEnd('\\') + ".log", sb.ToString(), Encoding.UTF8);
            return code;
        }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new MainForm(args));
        return 0;
    }
}
