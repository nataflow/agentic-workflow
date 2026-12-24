"""Kosakata Indonesia yang lazim muncul di nama kode, beserta padanan Inggrisnya (Langkah 45 A8).

Hanya kata yang tidak bermakna ganda. Sengaja tidak dimuat:

- kata yang dieja sama di kedua bahasa atau lazim di kode Inggris (`data`, `status`, `total`, `detail`, `format`,
  `menu`, `admin`, `bank`, `jam`, `main`, `dan`, `atas`);
- istilah lokal tanpa padanan pas (`npwp`, `nik`, `kelurahan`, `kecamatan`, `kabupaten`, `rt`, `rw`, `bpjs`).
"""

from typing import Dict, Tuple

_TABLE = """
aksi=action akun=account alamat=address alasan=reason anggota=member angka=number antrian=queue aturan=rule
awal=start,initial bahasa=language barang=item,goods baris=row,line batal=cancel batalkan=cancel bayar=pay
belum=pending beranda=home berhasil=success berkas=file berita=news biaya=cost,fee bidang=field buat=create
buka=open bulan=month bukti=proof,evidence cabang=branch cadangan=backup cari=search catatan=note cetak=print
daftar=list,register desa=village diskon=discount dokumen=document faktur=invoice gagal=failed gambar=image
gudang=warehouse gelar=title golongan=group hadir=present halaman=page hapus=delete,remove harga=price hari=day
harian=daily hasil=result hitung=calculate,count hubungan=relation isi=content izin=permission jabatan=position
jadwal=schedule jawaban=answer jenis=type,kind judul=title jumlah=quantity,count,amount kapasitas=capacity
karyawan=employee kategori=category kegiatan=activity kelas=class keluar=logout,exit kembali=back keranjang=cart
keterangan=description kirim=send,submit kode=code kolom=column komentar=comment konfirmasi=confirmation,confirm
kosong=empty kota=city kunci=key kurir=courier laporan=report lampiran=attachment langganan=subscription
lanjut=next lanjutkan=continue lihat=view lokasi=location masuk=login masukan=input mulai=start nama=name
nilai=value,score nomor=number negara=country pajak=tax pelanggan=customer pembayaran=payment pembeli=buyer
pemasok=supplier pembelian=purchase pemesanan=order,booking pencarian=search pengaturan=setting pengguna=user
pengiriman=shipment,delivery penjual=seller penjualan=sale penerima=recipient pengirim=sender peran=role
perbarui=update permintaan=request persetujuan=approval pertanyaan=question perusahaan=company pesan=message
pesanan=order pilih=select,choose pilihan=option,choice pindah=move produk=product proyek=project provinsi=province
rencana=plan riwayat=history rute=route saldo=balance sandi=password satuan=unit sebelumnya=previous selanjutnya=next
selesai=done,completed semua=all setuju=approve setujui=approve simpan=save stok=stock surat=letter tabel=table
tagihan=bill,invoice tahun=year tambah=add tambahkan=add tampil=show tampilkan=show tampilan=view,display
tanggal=date tautan=link terakhir=last tersedia=available tersimpan=saved tiket=ticket tinggi=height tombol=button
transaksi=transaction tugas=task tujuan=destination,goal tutup=close ubah=edit,change umur=age undangan=invitation
unduh=download unggah=upload urutan=order,sort urutkan=sort utama=primary waktu=time wajib=required warna=color
wilayah=region
"""

INDONESIAN_WORDS: Dict[str, Tuple[str, ...]] = {
    word: tuple(english.split(",")) for word, english in (pair.split("=", 1) for pair in _TABLE.split())}
