# CUPS driver for the Brother TD-2120N

Print **51 × 26 mm** labels (Brother RD, ID 422) on a Brother TD-2120N from any
Linux application (LibreOffice, gLabels, Inkscape, a web browser…), without
Brother's proprietary driver.

The driver uses [brother_ql](https://github.com/tuxite/brother_ql/tree/td-2120n)
(branch `td-2120n`), which adds what the TD series needs to brother_ql:
- the `ESC i U` media information;
- the compression mode, sent every time (otherwise the printer keeps the one P-touch Editor last set);
- the margins of the 203 dpi print head.

## How it works

```
application ──PDF──▶ CUPS ──▶ pdftotd2120n ──Brother raster──▶ socket://printer:9100
```

- `ppd/brother-td2120n.ppd`: a single paper size, 51 × 26 mm, offered to applications. The printable area is 47.8 × 19.6 mm (1.5 mm margins on the sides, 3 mm at the ends). Two options: *Black and White Threshold* and *Dithering*.
- `filter/pdftotd2120n`: renders each page at 203 dpi with `pdftoppm`, cuts out the printable area and converts it into raster instructions with brother_ql.
- `find-printer.py`: finds the printer with mDNS (Bonjour) and gives a URI with its `.local` host name, which keeps working when DHCP gives the printer a new address.
- `test/test_chart_51x26.pdf`: a vector calibration chart at the exact label size (`test/test_chart.py` regenerates it).

## Installation

Requirements (Debian/Ubuntu):

```bash
sudo apt install cups python3-venv poppler-utils git avahi-daemon libnss-mdns
```

Then, with the printer switched on and on the network:

```bash
sudo ./install.sh
```

The script:
- installs brother_ql (branch `td-2120n`) in a separate Python environment, `/opt/brother-td2120n/venv`;
- installs the filter in `/usr/lib/cups/filter` and the PPD in `/usr/share/ppd/brother-td2120n/`;
- creates the `TD-2120N` queue, not shared, for the printer found with mDNS.

Variants:

```bash
sudo ./install.sh socket://BRNxxxxxxxxxxxx.local:9100 TD-2120N   # explicit URI and queue name
```

```bash
sudo BROTHER_QL=/path/to/brother_ql ./install.sh                 # brother_ql from a local checkout
```

```bash
sudo ./install.sh --uninstall                                    # remove everything
```

The printer's host name is `BRN` followed by its MAC address (see the network configuration report or the web interface).

Test:

```bash
lp -d TD-2120N test/test_chart_51x26.pdf
```

The frame should fall 1.5 mm from the sides and 3 mm from the ends of the label.

## Usage

- **LibreOffice Writer:** choose the `TD-2120N` printer. The page size belongs to the document: in *Format ▸ Page Style*, set 50.8 × 25.6 mm, landscape, with 1.5 mm left and right margins and 3 mm top and bottom margins. One page = one label.
- **Other applications:** choose the "51 x 26 mm" paper size. A portrait page is rotated automatically. A page of another size is scaled down and centred, with a warning in the CUPS job log.
- **Command line:** `lp -d TD-2120N -o BrThreshold=60 -o BrDither=True file.pdf`.

## TD-2120N tips

- **Disable IPP and AirPrint** in the printer's web interface (*Network ▸ Protocol*), keeping *Raw Port* and *mDNS*. Otherwise applications also offer a "Brother_TD_2120N" IPP Everywhere destination, which only knows Letter and A4.
- If `cups-browsed` still creates a queue automatically, add `BrowseFilter NOT usb_MDL TD-2120N` to `/etc/cups/cups-browsed.conf`.
- **Web interface password:** it is printed on the sticker under the printer, hidden by the battery pack when one is fitted.
- **Application firewall (OpenSnitch…):** allow the CUPS `socket` backend to reach port 9100, otherwise jobs stay stuck with "The printer is unreachable at this time".

## Limitations

- Only one label size for now (51 × 26 mm), the only one tested. To add another, add the label to brother_ql (with its 127 bytes of media information), then a `PageSize` entry to the PPD.
- Tested on the TD-2120N only (firmware 1.14). The TD-2130N uses the same protocol but has not been tried.

## License

GPL-3.0, like brother_ql.
