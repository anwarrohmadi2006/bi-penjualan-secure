/**
 * Kimball ETL & Secure Read-Only Web App API
 * Arsitektur: Google Sheets (Restricted) -> Apps Script (Batch ETL + doPost API) -> Streamlit
 *
 * Script Properties yang wajib diisi (Project Settings -> Script Properties):
 * - API_TOKEN : token rahasia acak (samakan dengan .streamlit/secrets.toml)
 */

const SPREADSHEET_ID = "19td0oZHWug0q3PHTMXIp4raYMBn1B3PnIq9EBw-k688";
const SHEET_WAKTU = "Dimensi Waktu";
const SHEET_PRODUK = "Dimensi Produk";
const SHEET_CABANG = "Dimensi Cabang";
const SHEET_FAKTA = "Fakta Penjualan";

const SHEET_FACT_MART = "FACT_PENJUALAN_MART";
const SHEET_QUARANTINE = "QUARANTINE";
const SHEET_META = "META_SYNC";

/**
 * Menu kustom di Google Sheets untuk sinkronisasi manual instan.
 */
function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu("BI Kimball")
    .addItem("Sync Kimball Sekarang", "runKimballETL")
    .addToUi();
}

/**
 * Tahap 2: Kimball Batch ETL Engine
 * - Anti-bentrok via LockService
 * - Validasi referensial ke tabel dimensi
 * - Baris error masuk ke tab QUARANTINE
 * - Output bersih ditulis 1x batch (setValues) ke FACT_PENJUALAN_MART
 * - Watermark waktu sync dicatat di META_SYNC
 */
function runKimballETL() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(30000)) {
    throw new Error("ETL sedang berjalan di proses lain. Coba beberapa saat lagi.");
  }

  try {
    const ss = SpreadsheetApp.openById(SPREADSHEET_ID);
    const waktuRows = readSheetAsObjects_(ss, SHEET_WAKTU);
    const produkRows = readSheetAsObjects_(ss, SHEET_PRODUK);
    const cabangRows = readSheetAsObjects_(ss, SHEET_CABANG);
    const faktaRows = readSheetAsObjects_(ss, SHEET_FAKTA);

    const mapWaktu = indexBy_(waktuRows, "ID Waktu");
    const mapProduk = indexBy_(produkRows, "ID Produk");
    const mapCabang = indexBy_(cabangRows, "ID Cabang");

    const martHeaders = [
      "ID Fakta",
      "ID Waktu",
      "Tanggal",
      "Tahun",
      "Bulan",
      "ID Produk",
      "Nama Produk",
      "Kategori",
      "ID Cabang",
      "Nama_Cabang",
      "Jumlah Terjual",
      "Harga Satuan",
      "Total Penjualan"
    ];

    const quarantineHeaders = [
      "Baris Sumber",
      "ID Fakta",
      "ID Waktu",
      "ID Produk",
      "ID Cabang",
      "Jumlah Terjual",
      "Harga Satuan",
      "Total Penjualan",
      "Alasan Error"
    ];

    const validRows = [];
    const errorRows = [];

    faktaRows.forEach((row, idx) => {
      const reasons = [];
      const idFakta = String(row["ID Fakta"] || "").trim();
      const idWaktu = String(row["ID Waktu"] || "").trim();
      const idProduk = String(row["ID Produk"] || "").trim();
      const idCabang = String(row["ID Cabang"] || "").trim();

      const qty = Number(row["Jumlah Terjual"]);
      const harga = Number(row["Harga Satuan"]);
      const total = Number(row["Total Penjualan"]);

      const dimW = mapWaktu[idWaktu];
      const dimP = mapProduk[idProduk];
      const dimC = mapCabang[idCabang];

      if (!idFakta) reasons.push("ID Fakta kosong");
      if (!dimW) reasons.push("ID Waktu tidak ditemukan");
      if (!dimP) reasons.push("ID Produk tidak ditemukan");
      if (!dimC) reasons.push("ID Cabang tidak ditemukan");
      if (isNaN(qty) || qty <= 0) reasons.push("Jumlah Terjual tidak valid");
      if (isNaN(harga) || harga <= 0) reasons.push("Harga Satuan tidak valid");
      if (isNaN(total) || total <= 0) reasons.push("Total Penjualan tidak valid");

      if (reasons.length > 0) {
        errorRows.push([
          idx + 2,
          idFakta,
          idWaktu,
          idProduk,
          idCabang,
          row["Jumlah Terjual"],
          row["Harga Satuan"],
          row["Total Penjualan"],
          reasons.join("; ")
        ]);
      } else {
        const rawTanggal = row["Tanggal"] || dimW["Tanggal"] || "";
        const tanggalStr =
          rawTanggal instanceof Date
            ? Utilities.formatDate(rawTanggal, "Asia/Jakarta", "yyyy-MM-dd")
            : String(rawTanggal).trim();

        validRows.push([
          idFakta,
          idWaktu,
          tanggalStr,
          Number(dimW["Tahun"]),
          String(dimW["Bulan"]).trim(),
          idProduk,
          String(dimP["Nama Produk"]).trim(),
          String(dimP["Kategori"]).trim(),
          idCabang,
          String(dimC["Nama_Cabang"]).trim(),
          qty,
          harga,
          total
        ]);
      }
    });

    writeTable_(ss, SHEET_FACT_MART, martHeaders, validRows);
    writeTable_(ss, SHEET_QUARANTINE, quarantineHeaders, errorRows);

    const nowIso = Utilities.formatDate(new Date(), "Asia/Jakarta", "yyyy-MM-dd HH:mm:ss 'WIB'");
    writeTable_(
      ss,
      SHEET_META,
      ["key", "value"],
      [
        ["last_sync", nowIso],
        ["valid_count", validRows.length],
        ["quarantine_count", errorRows.length]
      ]
    );
  } finally {
    lock.releaseLock();
  }
}

/**
 * Tahap 3: Secure Read-Only Web App API
 * - Akses GET dari browser otomatis ditolak
 */
function doGet() {
  return jsonResponse_({ ok: false, error: "Method Not Allowed. Use POST with valid token." });
}

/**
 * Endpoint POST: validasi token dari PropertiesService, lalu kembalikan data matang (< 1 detik).
 * Body JSON: { "token": "...", "action": "get_data" | "sync" }
 */
function doPost(e) {
  try {
    const rawBody = e && e.postData && e.postData.contents ? e.postData.contents : "{}";
    const payload = JSON.parse(rawBody);
    const expectedToken = PropertiesService.getScriptProperties().getProperty("API_TOKEN");

    if (!expectedToken) {
      return jsonResponse_({ ok: false, error: "API_TOKEN belum dikonfigurasi di Script Properties." });
    }
    if (!payload.token || payload.token !== expectedToken) {
      return jsonResponse_({ ok: false, error: "Unauthorized: token tidak valid." });
    }

    if (payload.action === "sync") {
      runKimballETL();
    }

    const ss = SpreadsheetApp.openById(SPREADSHEET_ID);
    const martSheet = ss.getSheetByName(SHEET_FACT_MART);
    if (!martSheet) {
      runKimballETL();
    }

    const data = readSheetAsObjects_(ss, SHEET_FACT_MART);
    const quarantine = readSheetAsObjects_(ss, SHEET_QUARANTINE);
    const metaRows = readSheetAsObjects_(ss, SHEET_META);
    const meta = {};
    metaRows.forEach((r) => {
      meta[r.key] = r.value;
    });

    return jsonResponse_({
      ok: true,
      meta: meta,
      data: data,
      quarantine: quarantine
    });
  } catch (err) {
    return jsonResponse_({ ok: false, error: String(err) });
  }
}

/* ==================== HELPER FUNCTIONS ==================== */

function readSheetAsObjects_(ss, sheetName) {
  const sheet = ss.getSheetByName(sheetName);
  if (!sheet) return [];
  const values = sheet.getDataRange().getValues();
  if (values.length < 2) return [];

  const headers = values[0].map((h) => String(h).trim());
  const rows = [];
  for (let i = 1; i < values.length; i++) {
    const row = values[i];
    const isEmpty = row.every((cell) => cell === "" || cell === null);
    if (isEmpty) continue;
    const obj = {};
    headers.forEach((h, idx) => {
      obj[h] = row[idx];
    });
    rows.push(obj);
  }
  return rows;
}

function indexBy_(rows, keyCol) {
  const map = {};
  rows.forEach((r) => {
    const k = String(r[keyCol] || "").trim();
    if (k) map[k] = r;
  });
  return map;
}

function writeTable_(ss, sheetName, headers, rows) {
  let sheet = ss.getSheetByName(sheetName);
  if (!sheet) {
    sheet = ss.insertSheet(sheetName);
  }
  sheet.clearContents();
  const output = [headers].concat(rows);
  sheet.getRange(1, 1, output.length, headers.length).setValues(output);
}

function jsonResponse_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(
    ContentService.MimeType.JSON
  );
}
