"""
GXImageConverter - 1:1 Python port of HSDRaw/Tools/Textures/GXImageConverter.cs

This file is part of libWiiSharp
Copyright (C) 2009 Leathl

TPL conversion based on Wii.py by Xuzz, SquidMan, megazig, Matt_P, Omega and The Lemon Man.
Zetsubou by SquidMan was also a reference.

Adapted and simplified for use with HSDLib, then ported to Python.
"""

import struct
from enum import IntEnum
from typing import Tuple, List, Optional


# =============================================================================
# Shared utility functions (1:1 port of Shared class)
# =============================================================================

def add_padding(value: int, padding: int = 64) -> int:
    """Pads the given value to a multiple of the given padding value."""
    if value % padding != 0:
        value = value + (padding - (value % padding))
    return value


def swap16(value: int) -> int:
    """Swap endianness of 16-bit value."""
    return ((value & 0xFF) << 8) | ((value >> 8) & 0xFF)


def swap32(value: int) -> int:
    """Swap endianness of 32-bit value."""
    return (
        ((value & 0xFF) << 24) |
        ((value & 0xFF00) << 8) |
        ((value >> 8) & 0xFF00) |
        ((value >> 24) & 0xFF)
    )


def uint_array_to_byte_array(arr: List[int]) -> bytes:
    """Turns a uint array into a byte array."""
    result = bytearray()
    for value in arr:
        result.extend(struct.pack('<I', value & 0xFFFFFFFF))
    return bytes(result)


def byte_array_to_uint_array(data: bytes) -> List[int]:
    """Turns a byte array into a uint array."""
    count = len(data) // 4
    return [struct.unpack_from('<I', data, i * 4)[0] for i in range(count)]


# =============================================================================
# GXTexFmt and GXTlutFmt enums (from gx_11.py, duplicated for standalone use)
# =============================================================================

class GXTexFmt(IntEnum):
    I4 = 0
    I8 = 1
    IA4 = 2
    IA8 = 3
    RGB565 = 4
    RGB5A3 = 5
    RGBA8 = 6
    CI4 = 8
    CI8 = 9
    CI14X2 = 10
    CMP = 14


class GXTlutFmt(IntEnum):
    IA8 = 0
    RGB565 = 1
    RGB5A3 = 2


# =============================================================================
# GXImageConverter class - 1:1 port
# =============================================================================

class GXImageConverter:
    """
    Converts between GameCube texture formats and RGBA.
    1:1 port of HSDRaw/Tools/Textures/GXImageConverter.cs
    """
    
    @staticmethod
    def encode_image(rgba: bytes, width: int, height: int, 
                     format: GXTexFmt, palformat: GXTlutFmt) -> Tuple[bytes, bytes]:
        """
        Encode RGBA image data to GX texture format.
        Returns (image_data, palette_data).
        """
        return GXImageConverter._from_image(rgba, width, height, format, palformat)
    
    @staticmethod
    def decode_tpl(format: GXTexFmt, width: int, height: int, 
                   image_data: bytes, mipmap: int = 0) -> bytes:
        """Decode TPL/GX texture data to RGBA."""
        return GXImageConverter.decode_tpl_with_palette(
            format, width, height, image_data, 
            GXTlutFmt.RGB565, 0, bytes(), mipmap
        )
    
    @staticmethod
    def decode_tpl_with_palette(format: GXTexFmt, width: int, height: int,
                                 image_data: bytes, palformat: GXTlutFmt,
                                 color_count: int, palette_data: bytes,
                                 mipmap: int = 0) -> bytes:
        """Decode TPL/GX texture data to RGBA with palette support."""
        palette_data_rgba = []
        
        if mipmap != 0:
            mip_off = 0
            for i in range(mipmap):
                mip_off += GXImageConverter.get_image_size(
                    format, 
                    int(width / (2 ** i)), 
                    int(height / (2 ** i))
                )
            
            nw = int(width / (2 ** mipmap))
            nh = int(height / (2 ** mipmap))
            
            if nw < 8:
                nw = 8
            if nh < 8:
                nh = 8
            
            datalength = GXImageConverter.get_image_size(format, nw, nh)
            
            if mip_off + datalength > len(image_data):
                return bytes(datalength)
            
            image_data = image_data[mip_off:mip_off + datalength]
            width = nw
            height = nh
        
        if GXImageConverter.is_paletted_format(format):
            palette_data_rgba = GXImageConverter._palette_to_rgba(
                palformat, color_count, palette_data
            )
        
        if len(image_data) < GXImageConverter.get_image_size(format, width, height):
            return bytes(width * height * 4)
        
        if format == GXTexFmt.I4:
            return GXImageConverter._from_i4(image_data, width, height)
        elif format == GXTexFmt.I8:
            return GXImageConverter._from_i8(image_data, width, height)
        elif format == GXTexFmt.IA4:
            return GXImageConverter._from_ia4(image_data, width, height)
        elif format == GXTexFmt.IA8:
            return GXImageConverter._from_ia8(image_data, width, height)
        elif format == GXTexFmt.RGB565:
            return GXImageConverter._from_rgb565(image_data, width, height)
        elif format == GXTexFmt.RGB5A3:
            return GXImageConverter._from_rgb5a3(image_data, width, height)
        elif format == GXTexFmt.RGBA8:
            return GXImageConverter._from_rgba8(image_data, width, height)
        elif format == GXTexFmt.CI4:
            return GXImageConverter._from_ci4(image_data, palette_data_rgba, width, height)
        elif format == GXTexFmt.CI8:
            return GXImageConverter._from_ci8(image_data, palette_data_rgba, width, height)
        elif format == GXTexFmt.CI14X2:
            return GXImageConverter._from_ci14x2(image_data, palette_data_rgba, width, height)
        elif format == GXTexFmt.CMP:
            return GXImageConverter._from_cmp(image_data, width, height)
        else:
            return bytes()
    
    @staticmethod
    def _from_image(rgba: bytes, width: int, height: int,
                    format: GXTexFmt, pal_format: GXTlutFmt) -> Tuple[bytes, bytes]:
        """Convert RGBA to GX texture format."""
        pal_data = bytes()
        
        if format == GXTexFmt.CMP:
            return CMPREncode.convert_to(rgba, width, height), pal_data
        
        if format == GXTexFmt.CI8:
            return GXImageConverter._to_ci8(rgba, width, height, pal_format)
        
        if format == GXTexFmt.CI4:
            return GXImageConverter._to_ci4(rgba, width, height, pal_format)
        
        if format == GXTexFmt.CI14X2:
            return GXImageConverter._to_ci14(rgba, width, height, pal_format)
        
        # Convert to uint array for other formats
        pixel_data = byte_array_to_uint_array(rgba)
        return GXImageConverter._image_to_tpl(pixel_data, width, height, format), pal_data
    
    @staticmethod
    def _encode_palette(palette: bytes, pal_format: GXTlutFmt) -> bytes:
        """Encode palette data."""
        pal_data = bytearray(len(palette) // 2)
        
        for i in range(len(palette) // 4):
            a = palette[i * 4 + 3]
            r = palette[i * 4 + 2]
            g = palette[i * 4 + 1]
            b = palette[i * 4]
            
            if pal_format == GXTlutFmt.IA8:
                ia8 = GXImageConverter.encode_ia8(a, r, g, b)
                pal_data[i * 2] = (ia8 >> 8) & 0xFF
                pal_data[i * 2 + 1] = ia8 & 0xFF
            elif pal_format == GXTlutFmt.RGB565:
                rgb = GXImageConverter.encode_rgb565(b, g, r)
                pal_data[i * 2] = (rgb >> 8) & 0xFF
                pal_data[i * 2 + 1] = rgb & 0xFF
            elif pal_format == GXTlutFmt.RGB5A3:
                rgba3 = GXImageConverter.encode_rgba3(a, r, g, b)
                pal_data[i * 2] = (rgba3 >> 8) & 0xFF
                pal_data[i * 2 + 1] = rgba3 & 0xFF
        
        return bytes(pal_data)
    
    @staticmethod
    def _image_to_tpl(rgba: List[int], width: int, height: int, 
                      tpl_format: GXTexFmt) -> bytes:
        """Convert RGBA uint array to TPL format."""
        if tpl_format == GXTexFmt.I4:
            return GXImageConverter._to_i4(rgba, width, height)
        elif tpl_format == GXTexFmt.I8:
            return GXImageConverter._to_i8(rgba, width, height)
        elif tpl_format == GXTexFmt.IA4:
            return GXImageConverter._to_ia4(rgba, width, height)
        elif tpl_format == GXTexFmt.IA8:
            return GXImageConverter._to_ia8(rgba, width, height)
        elif tpl_format == GXTexFmt.RGB565:
            return GXImageConverter._to_rgb565(rgba, width, height)
        elif tpl_format == GXTexFmt.RGB5A3:
            return GXImageConverter._to_rgb5a3(rgba, width, height)
        elif tpl_format == GXTexFmt.RGBA8:
            return GXImageConverter._to_rgba8(rgba, width, height)
        else:
            raise ValueError(f"{tpl_format} - Format not supported!")
    
    @staticmethod
    def is_paletted_format(format: GXTexFmt) -> bool:
        """Check if format uses a palette."""
        return format in (GXTexFmt.CI4, GXTexFmt.CI8, GXTexFmt.CI14X2)
    
    @staticmethod
    def get_image_size(format: GXTexFmt, width: int, height: int) -> int:
        """Get the size in bytes for an image of the given format and dimensions."""
        if width % 4 != 0:
            width += 4 - (width % 4)
        
        size = width * height
        
        if format in (GXTexFmt.CI4, GXTexFmt.I4, GXTexFmt.CMP):
            return size // 2
        elif format in (GXTexFmt.IA4, GXTexFmt.I8, GXTexFmt.CI14X2, GXTexFmt.CI8):
            return size
        elif format in (GXTexFmt.IA8, GXTexFmt.RGB565, GXTexFmt.RGB5A3):
            return size * 2
        elif format == GXTexFmt.RGBA8:
            return size * 4
        else:
            return size
    
    @staticmethod
    def _avg(w0: int, w1: int, c0: int, c1: int) -> int:
        """Average two RGB565 colors."""
        a0 = c0 >> 11
        a1 = c1 >> 11
        a = (w0 * a0 + w1 * a1) // (w0 + w1)
        c = (a << 11) & 0xFFFF
        
        a0 = (c0 >> 5) & 63
        a1 = (c1 >> 5) & 63
        a = (w0 * a0 + w1 * a1) // (w0 + w1)
        c = c | ((a << 5) & 0xFFFF)
        
        a0 = c0 & 31
        a1 = c1 & 31
        a = (w0 * a0 + w1 * a1) // (w0 + w1)
        c = c | a
        
        return c
    
    @staticmethod
    def _palette_to_rgba(format: GXTlutFmt, count: int, data: bytes) -> List[int]:
        """Convert palette data to RGBA uint array."""
        output = [0] * count
        
        for i in range(count):
            if i * 2 + 1 >= len(data):
                continue
            
            pixel = (data[i * 2] << 8) | data[i * 2 + 1]
            
            if format == GXTlutFmt.IA8:
                r = pixel & 0xFF
                b = r
                g = r
                a = pixel >> 8
            elif format == GXTlutFmt.RGB565:
                b = (((pixel >> 11) & 0x1F) << 3) & 0xFF
                g = (((pixel >> 5) & 0x3F) << 2) & 0xFF
                r = (((pixel >> 0) & 0x1F) << 3) & 0xFF
                a = 255
            else:  # RGB5A3
                a, r, g, b = GXImageConverter.decode_rgba3(pixel)
            
            output[i] = (r << 0) | (g << 8) | (b << 16) | (a << 24)
        
        return output
    
    # =========================================================================
    # RGBA8 conversion
    # =========================================================================
    
    @staticmethod
    def _from_rgba8(tpl: bytes, width: int, height: int) -> bytes:
        """Decode RGBA8 format."""
        output = [0] * (width * height)
        inp = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 4):
                for k in range(2):
                    for y1 in range(y, y + 4):
                        for x1 in range(x, x + 4):
                            if inp * 2 + 1 >= len(tpl):
                                inp += 1
                                continue
                            
                            # Read as big-endian (GameCube native byte order)
                            pixel = (tpl[inp * 2] << 8) | tpl[inp * 2 + 1]
                            inp += 1
                            
                            if x1 >= width or y1 >= height:
                                continue
                            
                            if k == 0:
                                a = (pixel >> 8) & 0xFF
                                r = (pixel >> 0) & 0xFF
                                output[x1 + y1 * width] |= (r << 16) | (a << 24)
                            else:
                                g = (pixel >> 8) & 0xFF
                                b = (pixel >> 0) & 0xFF
                                output[x1 + y1 * width] |= (g << 8) | (b << 0)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_rgba8(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to RGBA8 format."""
        output = bytearray(add_padding(w, 4) * add_padding(h, 4) * 4)
        z = 0
        iv = 0
        lr = [0] * 32
        lg = [0] * 32
        lb = [0] * 32
        la = [0] * 32
        
        for y1 in range(0, h, 4):
            for x1 in range(0, w, 4):
                for y in range(y1, y1 + 4):
                    for x in range(x1, x1 + 4):
                        if y >= h or x >= w:
                            rgba = 0
                        else:
                            rgba = pixeldata[x + y * w]
                        
                        lr[z] = (rgba >> 16) & 0xFF
                        lg[z] = (rgba >> 8) & 0xFF
                        lb[z] = (rgba >> 0) & 0xFF
                        la[z] = (rgba >> 24) & 0xFF
                        z += 1
                
                if z == 16:
                    for i in range(16):
                        output[iv] = la[i]
                        output[iv + 1] = lr[i]
                        iv += 2
                    for i in range(16):
                        output[iv] = lg[i]
                        output[iv + 1] = lb[i]
                        iv += 2
                    z = 0
        
        return bytes(output)
    
    # =========================================================================
    # RGB5A3 conversion
    # =========================================================================
    
    @staticmethod
    def _from_rgb5a3(tpl: bytes, width: int, height: int) -> bytes:
        """Decode RGB5A3 format."""
        output = [0] * (width * height)
        inp = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 4):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 4):
                        if inp * 2 + 1 >= len(tpl):
                            inp += 1
                            continue
                        
                        # Read as big-endian (GameCube native byte order)
                        pixel = (tpl[inp * 2] << 8) | tpl[inp * 2 + 1]
                        inp += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        a, r, g, b = GXImageConverter.decode_rgba3(pixel)
                        output[y1 * width + x1] = (r << 0) | (g << 8) | (b << 16) | (a << 24)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_rgb5a3(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to RGB5A3 format."""
        z = -1
        output = bytearray(add_padding(w, 4) * add_padding(h, 4) * 2)
        
        for y1 in range(0, h, 4):
            for x1 in range(0, w, 4):
                for y in range(y1, y1 + 4):
                    for x in range(x1, x1 + 4):
                        if y >= h or x >= w:
                            newpixel = 0
                        else:
                            rgba = pixeldata[x + y * w]
                            r = (rgba >> 16) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            b = (rgba >> 0) & 0xFF
                            a = (rgba >> 24) & 0xFF
                            newpixel = GXImageConverter.encode_rgba3(a, r, g, b)
                        
                        z += 1
                        output[z] = (newpixel >> 8) & 0xFF
                        z += 1
                        output[z] = newpixel & 0xFF
        
        return bytes(output)
    
    @staticmethod
    def encode_rgba3(a: int, r: int, g: int, b: int) -> int:
        """Encode RGBA to RGB5A3 format."""
        if a < 0xFF:  # RGB4A3
            r //= 16
            g //= 16
            b //= 16
            a //= 32
            return (a << 12) | (r << 8) | (g << 4) | b
        else:  # RGB5
            r //= 8
            g //= 8
            b //= 8
            return (1 << 15) | (r << 10) | (g << 5) | b
    
    @staticmethod
    def decode_rgba3(pixel: int) -> Tuple[int, int, int, int]:
        """Decode RGB5A3 pixel to (a, r, g, b)."""
        if (pixel & (1 << 15)) != 0:  # RGB555
            a = 255
            b = (((pixel >> 10) & 0x1F) * 255) // 31
            g = (((pixel >> 5) & 0x1F) * 255) // 31
            r = (((pixel >> 0) & 0x1F) * 255) // 31
        else:  # RGB4A3
            a = (((pixel >> 12) & 0x07) * 255) // 7
            b = (((pixel >> 8) & 0x0F) * 255) // 15
            g = (((pixel >> 4) & 0x0F) * 255) // 15
            r = (((pixel >> 0) & 0x0F) * 255) // 15
        return a, r, g, b
    
    # =========================================================================
    # RGB565 conversion
    # =========================================================================
    
    @staticmethod
    def _from_rgb565(tpl: bytes, width: int, height: int) -> bytes:
        """Decode RGB565 format."""
        output = [0] * (width * height)
        inp = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 4):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 4):
                        if inp * 2 + 1 >= len(tpl):
                            inp += 1
                            continue
                        
                        # Read as big-endian (GameCube native byte order)
                        pixel = (tpl[inp * 2] << 8) | tpl[inp * 2 + 1]
                        inp += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        b = (((pixel >> 11) & 0x1F) << 3) & 0xFF
                        g = (((pixel >> 5) & 0x3F) << 2) & 0xFF
                        r = (((pixel >> 0) & 0x1F) << 3) & 0xFF
                        
                        output[y1 * width + x1] = (r << 0) | (g << 8) | (b << 16) | (255 << 24)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_rgb565(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to RGB565 format."""
        z = -1
        output = bytearray(add_padding(w, 4) * add_padding(h, 4) * 2)
        
        for y1 in range(0, h, 4):
            for x1 in range(0, w, 4):
                for y in range(y1, y1 + 4):
                    for x in range(x1, x1 + 4):
                        if y >= h or x >= w:
                            newpixel = 0
                        else:
                            rgba = pixeldata[x + y * w]
                            b = (rgba >> 16) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            r = (rgba >> 0) & 0xFF
                            newpixel = GXImageConverter.encode_rgb565(r, g, b)
                        
                        z += 1
                        output[z] = (newpixel >> 8) & 0xFF
                        z += 1
                        output[z] = newpixel & 0xFF
        
        return bytes(output)
    
    @staticmethod
    def encode_rgb565(r: int, g: int, b: int) -> int:
        """Encode RGB to RGB565 format."""
        return ((b >> 3) << 11) | ((g >> 2) << 5) | ((r >> 3) << 0)
    
    # =========================================================================
    # I4 conversion
    # =========================================================================
    
    @staticmethod
    def _from_i4(tpl: bytes, width: int, height: int) -> bytes:
        """Decode I4 format."""
        output = [0] * (width * height)
        inp = 0
        
        if width < 8 or height < 8:
            return uint_array_to_byte_array(output)
        
        for y in range(0, height, 8):
            for x in range(0, width, 8):
                for y1 in range(y, y + 8):
                    for x1 in range(x, x + 8, 2):
                        if inp >= len(tpl):
                            inp += 1
                            continue
                        
                        pixel = tpl[inp]
                        inp += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        i = (pixel >> 4) * 255 // 15
                        output[y1 * width + x1] = (i << 0) | (i << 8) | (i << 16) | (i << 24)
                        
                        i = (pixel & 0x0F) * 255 // 15
                        if y1 * width + x1 + 1 < len(output):
                            output[y1 * width + x1 + 1] = (i << 0) | (i << 8) | (i << 16) | (i << 24)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_i4(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to I4 format."""
        inp = 0
        output = bytearray(add_padding(w, 8) * add_padding(h, 8) // 2)
        
        for y1 in range(0, h, 8):
            for x1 in range(0, w, 8):
                for y in range(y1, y1 + 8):
                    for x in range(x1, x1 + 8, 2):
                        if x >= w or y >= h:
                            newpixel = 0
                        else:
                            rgba = pixeldata[x + y * w]
                            r = (rgba >> 0) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            b = (rgba >> 16) & 0xFF
                            i1 = ((r + g + b) // 3) & 0xFF
                            
                            if x + y * w + 1 >= len(pixeldata):
                                rgba = 0
                            else:
                                rgba = pixeldata[x + y * w + 1]
                            
                            r = (rgba >> 0) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            b = (rgba >> 16) & 0xFF
                            i2 = ((r + g + b) // 3) & 0xFF
                            
                            newpixel = (((i1 * 15) // 255) << 4) | (((i2 * 15) // 255) & 0xF)
                        
                        if inp < len(output):
                            output[inp] = newpixel
                        inp += 1
        
        return bytes(output)
    
    # =========================================================================
    # I8 conversion
    # =========================================================================
    
    @staticmethod
    def _from_i8(tpl: bytes, width: int, height: int) -> bytes:
        """Decode I8 format."""
        output = [0] * (width * height)
        inp = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 8):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 8):
                        if inp >= len(tpl):
                            inp += 1
                            continue
                        
                        pixel = tpl[inp]
                        inp += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        output[y1 * width + x1] = (pixel << 0) | (pixel << 8) | (pixel << 16) | (pixel << 24)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_i8(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to I8 format."""
        inp = 0
        output = bytearray(add_padding(w, 8) * add_padding(h, 4))
        
        for y1 in range(0, h, 4):
            for x1 in range(0, w, 8):
                for y in range(y1, y1 + 4):
                    for x in range(x1, x1 + 8):
                        if x >= w or y >= h:
                            newpixel = 0
                        else:
                            rgba = pixeldata[x + y * w]
                            r = (rgba >> 0) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            b = (rgba >> 16) & 0xFF
                            newpixel = GXImageConverter.encode_i8(r, g, b)
                        
                        if inp < len(output):
                            output[inp] = newpixel
                        inp += 1
        
        return bytes(output)
    
    @staticmethod
    def encode_i8(r: int, g: int, b: int) -> int:
        """Encode RGB to I8 (grayscale)."""
        return ((r + g + b) // 3) & 0xFF
    
    # =========================================================================
    # IA4 conversion
    # =========================================================================
    
    @staticmethod
    def _from_ia4(tpl: bytes, width: int, height: int) -> bytes:
        """Decode IA4 format."""
        output = [0] * (width * height)
        inp = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 8):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 8):
                        if inp >= len(tpl):
                            inp += 1
                            continue
                        
                        pixel = tpl[inp]
                        inp += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        i = ((pixel & 0x0F) * 255 // 15) & 0xFF
                        a = (((pixel >> 4) * 255) // 15) & 0xFF
                        
                        output[y1 * width + x1] = (i << 0) | (i << 8) | (i << 16) | (a << 24)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_ia4(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to IA4 format."""
        inp = 0
        output = bytearray(add_padding(w, 8) * add_padding(h, 4))
        
        for y1 in range(0, h, 4):
            for x1 in range(0, w, 8):
                for y in range(y1, y1 + 4):
                    for x in range(x1, x1 + 8):
                        if x >= w or y >= h:
                            newpixel = 0
                        else:
                            rgba = pixeldata[x + y * w]
                            r = (rgba >> 0) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            b = (rgba >> 16) & 0xFF
                            i = ((r + g + b) // 3) & 0xFF
                            a = (rgba >> 24) & 0xFF
                            newpixel = (((i * 15) // 255) & 0xF) | (((a * 15) // 255) << 4)
                        
                        if inp < len(output):
                            output[inp] = newpixel
                        inp += 1
        
        return bytes(output)
    
    # =========================================================================
    # IA8 conversion
    # =========================================================================
    
    @staticmethod
    def _from_ia8(tpl: bytes, width: int, height: int) -> bytes:
        """Decode IA8 format."""
        output = [0] * (width * height)
        inp = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 4):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 4):
                        if inp * 2 + 1 >= len(tpl):
                            inp += 1
                            continue
                        
                        # Read as big-endian (GameCube native byte order)
                        pixel = (tpl[inp * 2] << 8) | tpl[inp * 2 + 1]
                        inp += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        a = (pixel >> 8) & 0xFF
                        i = pixel & 0xFF
                        
                        output[y1 * width + x1] = (i << 0) | (i << 8) | (i << 16) | (a << 24)
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_ia8(pixeldata: List[int], w: int, h: int) -> bytes:
        """Encode to IA8 format."""
        inp = 0
        output = bytearray(add_padding(w, 4) * add_padding(h, 4) * 2)
        
        for y1 in range(0, h, 4):
            for x1 in range(0, w, 4):
                for y in range(y1, y1 + 4):
                    for x in range(x1, x1 + 4):
                        if x >= w or y >= h:
                            newpixel = 0
                        else:
                            rgba = pixeldata[x + y * w]
                            r = (rgba >> 0) & 0xFF
                            g = (rgba >> 8) & 0xFF
                            b = (rgba >> 16) & 0xFF
                            a = (rgba >> 24) & 0xFF
                            newpixel = GXImageConverter.encode_ia8(a, r, g, b)
                        
                        output[inp] = (newpixel >> 8) & 0xFF
                        output[inp + 1] = newpixel & 0xFF
                        inp += 2
        
        return bytes(output)
    
    @staticmethod
    def encode_ia8(a: int, r: int, g: int, b: int) -> int:
        """Encode RGBA to IA8 format."""
        i = ((r + g + b) // 3) & 0xFF
        return (a << 8) | i
    
    # =========================================================================
    # CI4 conversion
    # =========================================================================
    
    @staticmethod
    def _from_ci4(tpl: bytes, palette_data: List[int], width: int, height: int) -> bytes:
        """Decode CI4 (4-bit indexed) format."""
        output = [0] * (width * height)
        i = 0
        
        for y in range(0, height, 8):
            for x in range(0, width, 8):
                for y1 in range(y, y + 8):
                    for x1 in range(x, x + 8, 2):
                        if i >= len(tpl):
                            i += 1
                            continue
                        
                        pixel = tpl[i]
                        i += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        idx1 = pixel >> 4
                        idx2 = pixel & 0x0F
                        
                        if idx1 < len(palette_data):
                            output[y1 * width + x1] = palette_data[idx1]
                        if y1 * width + x1 + 1 < len(output) and idx2 < len(palette_data):
                            output[y1 * width + x1 + 1] = palette_data[idx2]
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_ci4(rgba: bytes, width: int, height: int, 
                pal_format: GXTlutFmt) -> Tuple[bytes, bytes]:
        """Encode to CI4 format using color quantization."""
        # Simple quantization - find 16 most common colors
        palette, ci4_data = GXImageConverter._quantize_colors(rgba, width, height, 16)
        pal_data = GXImageConverter._encode_palette(palette, pal_format)
        
        # Swizzle the data
        swizzle = bytearray(add_padding(width, 8) * add_padding(height, 8) // 2)
        
        num_blocks_h = add_padding(height, 8) // 8
        num_blocks_w = add_padding(width, 8) // 8
        
        index = 0
        for y_block in range(num_blocks_h):
            for x_block in range(num_blocks_w):
                for py in range(8):
                    for px in range(0, 8, 2):
                        val = 0
                        if (x_block * 8) + px < width and (y_block * 8) + py < height:
                            idx = width * ((y_block * 8) + py) + (x_block * 8) + px
                            if idx < len(ci4_data):
                                val = (ci4_data[idx] & 0xF) << 4
                        
                        if (x_block * 8) + px + 1 < width and (y_block * 8) + py < height:
                            idx = width * ((y_block * 8) + py) + (x_block * 8) + px + 1
                            if idx < len(ci4_data):
                                val |= ci4_data[idx] & 0xF
                        
                        if index < len(swizzle):
                            swizzle[index] = val
                        index += 1
        
        return bytes(swizzle), pal_data
    
    # =========================================================================
    # CI8 conversion
    # =========================================================================
    
    @staticmethod
    def _from_ci8(tpl: bytes, palette_data: List[int], width: int, height: int) -> bytes:
        """Decode CI8 (8-bit indexed) format."""
        output = [0] * (width * height)
        i = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 8):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 8):
                        if i >= len(tpl):
                            i += 1
                            continue
                        
                        pixel = tpl[i]
                        i += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        if pixel < len(palette_data):
                            output[y1 * width + x1] = palette_data[pixel]
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_ci8(rgba: bytes, width: int, height: int,
                pal_format: GXTlutFmt) -> Tuple[bytes, bytes]:
        """Encode to CI8 format using color quantization."""
        palette, ci8_data = GXImageConverter._quantize_colors(rgba, width, height, 256)
        pal_data = GXImageConverter._encode_palette(palette, pal_format)
        
        swizzle = bytearray(add_padding(width, 8) * add_padding(height, 4))
        
        num_blocks_h = add_padding(height, 4) // 4
        num_blocks_w = add_padding(width, 8) // 8
        
        index = 0
        for y_block in range(num_blocks_h):
            for x_block in range(num_blocks_w):
                for py in range(4):
                    for px in range(8):
                        if (x_block * 8) + px < width and (y_block * 4) + py < height:
                            idx = width * ((y_block * 4) + py) + (x_block * 8) + px
                            if idx < len(ci8_data):
                                swizzle[index] = ci8_data[idx]
                        index += 1
        
        return bytes(swizzle), pal_data
    
    # =========================================================================
    # CI14X2 conversion
    # =========================================================================
    
    @staticmethod
    def _from_ci14x2(tpl: bytes, palette_data: List[int], width: int, height: int) -> bytes:
        """Decode CI14X2 (14-bit indexed) format."""
        output = [0] * (width * height)
        i = 0
        
        for y in range(0, height, 4):
            for x in range(0, width, 4):
                for y1 in range(y, y + 4):
                    for x1 in range(x, x + 4):
                        if i * 2 + 1 >= len(tpl):
                            i += 1
                            continue
                        
                        # Read as big-endian (GameCube native byte order)
                        pixel = (tpl[i * 2] << 8) | tpl[i * 2 + 1]
                        i += 1
                        
                        if y1 >= height or x1 >= width:
                            continue
                        
                        idx = pixel & 0x3FFF
                        if idx < len(palette_data):
                            output[y1 * width + x1] = palette_data[idx]
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def _to_ci14(rgba: bytes, width: int, height: int,
                 pal_format: GXTlutFmt) -> Tuple[bytes, bytes]:
        """Encode to CI14X2 format."""
        palette, ci14_data = GXImageConverter._quantize_colors(rgba, width, height, 488)
        pal_data = GXImageConverter._encode_palette(palette, pal_format)
        
        swizzle = bytearray(add_padding(width, 4) * add_padding(height, 4) * 2)
        
        num_blocks_h = add_padding(height, 4) // 4
        num_blocks_w = add_padding(width, 4) // 4
        
        index = 0
        for y_block in range(num_blocks_h):
            for x_block in range(num_blocks_w):
                for py in range(4):
                    for px in range(4):
                        if (x_block * 4) + px < width and (y_block * 4) + py < height:
                            idx = width * ((y_block * 4) + py) + (x_block * 4) + px
                            swizzle[index] = 0
                            if idx < len(ci14_data):
                                swizzle[index + 1] = ci14_data[idx]
                        index += 2
        
        return bytes(swizzle), pal_data
    
    # =========================================================================
    # CMP (CMPR/DXT1/S3TC) conversion
    # =========================================================================
    
    @staticmethod
    def _from_cmp(tpl: bytes, width: int, height: int) -> bytes:
        """Decode CMP (CMPR/DXT1) format."""
        output = [0] * (width * height)
        c = [0, 0, 0, 0]
        inp = 0
        
        for y in range(height):
            for x in range(width):
                ww = add_padding(width, 8)
                
                x0 = x & 0x03
                x1 = (x >> 2) & 0x01
                x2 = x >> 3
                
                y0 = y & 0x03
                y1 = (y >> 2) & 0x01
                y2 = y >> 3
                
                off = (8 * x1) + (16 * y1) + (32 * x2) + (4 * ww * y2)
                
                if off + 7 >= len(tpl):
                    inp += 1
                    continue
                
                c[0] = GXImageConverter._make_color565(tpl[off + 1] & 0xFF, tpl[off + 0] & 0xFF)
                c[1] = GXImageConverter._make_color565(tpl[off + 3] & 0xFF, tpl[off + 2] & 0xFF)
                
                c0_val = ((tpl[off] & 0xFF) << 8) | (tpl[off + 1] & 0xFF)
                c1_val = ((tpl[off + 2] & 0xFF) << 8) | (tpl[off + 3] & 0xFF)
                mode = c0_val > c1_val
                
                if mode:
                    r = (2 * GXImageConverter.get_red(c[0]) + GXImageConverter.get_red(c[1])) // 3
                    g = (2 * GXImageConverter.get_green(c[0]) + GXImageConverter.get_green(c[1])) // 3
                    b = (2 * GXImageConverter.get_blue(c[0]) + GXImageConverter.get_blue(c[1])) // 3
                    c[2] = (0xFF << 24) | (r << 16) | (g << 8) | b
                    
                    r = (2 * GXImageConverter.get_red(c[1]) + GXImageConverter.get_red(c[0])) // 3
                    g = (2 * GXImageConverter.get_green(c[1]) + GXImageConverter.get_green(c[0])) // 3
                    b = (2 * GXImageConverter.get_blue(c[1]) + GXImageConverter.get_blue(c[0])) // 3
                    c[3] = (0xFF << 24) | (r << 16) | (g << 8) | b
                else:
                    r = (GXImageConverter.get_red(c[0]) + GXImageConverter.get_red(c[1])) // 2
                    g = (GXImageConverter.get_green(c[0]) + GXImageConverter.get_green(c[1])) // 2
                    b = (GXImageConverter.get_blue(c[0]) + GXImageConverter.get_blue(c[1])) // 2
                    c[2] = (0xFF << 24) | (r << 16) | (g << 8) | b
                    c[3] = 0
                
                # Read 32-bit pixel data (big-endian, no swap needed)
                pixel = struct.unpack_from('>I', tpl, off + 4)[0]
                
                ix = x0 + (4 * y0)
                raw = c[(pixel >> (30 - (2 * ix))) & 0x03]
                
                alpha = 0xFF
                if ((pixel >> (30 - (2 * ix))) & 0x03) == 3 and not mode:
                    alpha = 0x00
                
                output[inp] = (raw & 0x00FFFFFF) | (alpha << 24)
                inp += 1
        
        return uint_array_to_byte_array(output)
    
    @staticmethod
    def get_alpha(c: int) -> int:
        """Get alpha component from ARGB color."""
        return (c >> 24) & 0xFF
    
    @staticmethod
    def get_red(c: int) -> int:
        """Get red component from ARGB color."""
        return (c & 0x00FF0000) >> 16
    
    @staticmethod
    def get_green(c: int) -> int:
        """Get green component from ARGB color."""
        return (c & 0x0000FF00) >> 8
    
    @staticmethod
    def get_blue(c: int) -> int:
        """Get blue component from ARGB color."""
        return c & 0x000000FF
    
    @staticmethod
    def _make_color565(b1: int, b2: int) -> int:
        """Make ARGB color from RGB565 bytes."""
        bt = (b2 << 8) | b1
        
        a = 255
        r = (bt >> 11) & 0x1F
        g = (bt >> 5) & 0x3F
        b = bt & 0x1F
        
        r = (r << 3) | (r >> 2)
        g = (g << 2) | (g >> 4)
        b = (b << 3) | (b >> 2)
        
        return (a << 24) | (r << 16) | (g << 8) | b
    
    @staticmethod
    def to_cmp(data: bytes, width: int, height: int) -> bytes:
        """Encode RGBA to CMP (CMPR/DXT1) format."""
        return CMPREncode.convert_to(data, width, height)
    
    # =========================================================================
    # Color quantization helper (simplified - no ExoQuant dependency)
    # =========================================================================
    
    @staticmethod
    def _quantize_colors(rgba: bytes, width: int, height: int, 
                         num_colors: int) -> Tuple[bytes, bytes]:
        """
        Simple color quantization without ExoQuant.
        Returns (palette, indexed_data).
        """
        # Build color histogram
        color_counts = {}
        for i in range(0, len(rgba), 4):
            if i + 3 < len(rgba):
                color = (rgba[i], rgba[i+1], rgba[i+2], rgba[i+3])
                color_counts[color] = color_counts.get(color, 0) + 1
        
        # Get top N colors
        sorted_colors = sorted(color_counts.items(), key=lambda x: -x[1])
        palette_colors = [c[0] for c in sorted_colors[:num_colors]]
        
        # Pad palette to required size
        while len(palette_colors) < num_colors:
            palette_colors.append((0, 0, 0, 255))
        
        # Build palette bytes (BGRA order for encoding)
        palette = bytearray()
        for r, g, b, a in palette_colors:
            palette.extend([b, g, r, a])
        
        # Map pixels to palette indices
        indexed = bytearray()
        for i in range(0, len(rgba), 4):
            if i + 3 < len(rgba):
                color = (rgba[i], rgba[i+1], rgba[i+2], rgba[i+3])
                # Find closest color in palette
                best_idx = 0
                best_dist = float('inf')
                for idx, (pr, pg, pb, pa) in enumerate(palette_colors):
                    dist = (color[0] - pr) ** 2 + (color[1] - pg) ** 2 + (color[2] - pb) ** 2
                    if dist < best_dist:
                        best_dist = dist
                        best_idx = idx
                indexed.append(best_idx)
            else:
                indexed.append(0)
        
        return bytes(palette), bytes(indexed)


# =============================================================================
# CMPREncode class - 1:1 port of CMPREncode.cs
# =============================================================================

class CMPREncode:
    """
    CMPR (DXT1/S3TC) encoder.
    1:1 port of HSDRaw/Tools/Textures/CMPREncode.cs
    """
    
    BLOCK_HEIGHT = 8
    BLOCK_WIDTH = 8
    BLOCK_STRIDE = 32
    
    @staticmethod
    def convert_to(data: bytes, width: int, height: int) -> bytes:
        """Convert RGBA data to CMPR format."""
        result = bytearray(
            CMPREncode.round_width(width) // CMPREncode.BLOCK_WIDTH *
            CMPREncode.round_height(height) // CMPREncode.BLOCK_HEIGHT *
            CMPREncode.BLOCK_STRIDE
        )
        block = bytearray(CMPREncode.BLOCK_WIDTH * CMPREncode.BLOCK_HEIGHT * 4)
        
        i = 0
        for y in range(0, height, CMPREncode.BLOCK_HEIGHT):
            for x in range(0, width, CMPREncode.BLOCK_WIDTH):
                # Clear block
                for j in range(len(block)):
                    block[j] = 0
                
                # Copy block data
                for dy in range(min(CMPREncode.BLOCK_HEIGHT, height - y)):
                    src_start = ((y + dy) * width + x) * 4
                    dst_start = dy * CMPREncode.BLOCK_WIDTH * 4
                    copy_len = min(CMPREncode.BLOCK_WIDTH, width - x) * 4
                    
                    if src_start + copy_len <= len(data):
                        block[dst_start:dst_start + copy_len] = data[src_start:src_start + copy_len]
                
                block_result = CMPREncode._convert_block_to_cmpr(bytes(block))
                result[i * CMPREncode.BLOCK_STRIDE:(i + 1) * CMPREncode.BLOCK_STRIDE] = block_result
                i += 1
        
        return bytes(result)
    
    @staticmethod
    def _convert_block_to_cmpr(block: bytes) -> bytes:
        """Convert 8x8 block to CMPR."""
        result = bytearray(32)
        sub_block = bytearray(64)
        
        x = 0
        y = 0
        for i in range(len(block) // 64):
            # Copy sub-block data
            for row in range(4):
                src = x + y + row * 32
                dst = row * 16
                if src + 16 <= len(block):
                    sub_block[dst:dst + 16] = block[src:src + 16]
            
            x = 16 - x
            if x == 0:
                y = 128
            
            sub_result = CMPREncode._convert_block_to_quater_cmpr(bytes(sub_block))
            result[i * 8:(i + 1) * 8] = sub_result
        
        return bytes(result)
    
    @staticmethod
    def _convert_block_to_quater_cmpr(block: bytes) -> bytes:
        """Convert 4x4 sub-block to CMPR."""
        dist = col1 = col2 = -1
        alpha = False
        result = bytearray(8)
        
        # Find most distant color pair
        for i in range(15):
            if block[i * 4 + 3] < 16:
                alpha = True
            else:
                for j in range(i + 1, 16):
                    temp = CMPREncode._distance(block, i * 4, block, j * 4)
                    if temp > dist:
                        dist = temp
                        col1 = i
                        col2 = j
        
        # Build palette
        if dist == -1:
            palette = [
                bytearray([0, 0, 0, 0xFF]),
                bytearray([0xFF, 0xFF, 0xFF, 0xFF]),
                None,
                None
            ]
        else:
            palette = [bytearray(4) for _ in range(4)]
            palette[0][:3] = block[col1 * 4:col1 * 4 + 3]
            palette[0][3] = 0xFF
            palette[1][:3] = block[col2 * 4:col2 * 4 + 3]
            palette[1][3] = 0xFF
            
            # Check if colors are too similar
            if (palette[0][0] >> 3 == palette[1][0] >> 3 and
                palette[0][1] >> 2 == palette[1][1] >> 2 and
                palette[0][2] >> 3 == palette[1][2] >> 3):
                if palette[0][0] >> 3 == 0 and palette[0][1] >> 2 == 0 and palette[0][2] >> 3 == 0:
                    palette[1][0] = palette[1][1] = palette[1][2] = 0xFF
                else:
                    palette[1][0] = palette[1][1] = palette[1][2] = 0x00
        
        # Encode colors to RGB565
        result[0] = (palette[0][2] & 0xF8) | (palette[0][1] >> 5)
        result[1] = ((palette[0][1] << 3) & 0xE0) | (palette[0][0] >> 3)
        result[2] = (palette[1][2] & 0xF8) | (palette[1][1] >> 5)
        result[3] = ((palette[1][1] << 3) & 0xE0) | (palette[1][0] >> 3)
        
        # Check if we need to swap colors
        c0_val = (result[0] << 8) | result[1]
        c1_val = (result[2] << 8) | result[3]
        if (c0_val > c1_val) == alpha:
            result[0], result[2] = result[2], result[0]
            result[1], result[3] = result[3], result[1]
            palette[0], palette[1] = palette[1], palette[0]
        
        # Generate interpolated colors
        if not alpha:
            palette[2] = bytearray([
                ((palette[0][0] * 2 + palette[1][0]) // 3),
                ((palette[0][1] * 2 + palette[1][1]) // 3),
                ((palette[0][2] * 2 + palette[1][2]) // 3),
                0xFF
            ])
            palette[3] = bytearray([
                ((palette[0][0] + palette[1][0] * 2) // 3),
                ((palette[0][1] + palette[1][1] * 2) // 3),
                ((palette[0][2] + palette[1][2] * 2) // 3),
                0xFF
            ])
        else:
            palette[2] = bytearray([
                (palette[0][0] + palette[1][0]) >> 1,
                (palette[0][1] + palette[1][1]) >> 1,
                (palette[0][2] + palette[1][2]) >> 1,
                0xFF
            ])
            palette[3] = bytearray([0, 0, 0, 0])
        
        # Encode pixel indices
        for i in range(len(block) // 16):
            result[4 + i] = (
                (CMPREncode._least_distance(palette, block, i * 16 + 0) << 6) |
                (CMPREncode._least_distance(palette, block, i * 16 + 4) << 4) |
                (CMPREncode._least_distance(palette, block, i * 16 + 8) << 2) |
                CMPREncode._least_distance(palette, block, i * 16 + 12)
            )
        
        return bytes(result)
    
    @staticmethod
    def _swap_bits(b: int) -> int:
        """Swap bit pairs in a byte."""
        y = 0
        for i in range(0, 8, 2):
            y |= ((b >> (8 - i - 2)) & 0x3) << i
        return y
    
    @staticmethod
    def _least_distance(palette: List[bytearray], colour: bytes, offset: int) -> int:
        """Find palette index with least distance to color."""
        if colour[offset + 3] < 8:
            return 3
        
        dist = float('inf')
        best = 0
        
        for i in range(len(palette)):
            if palette[i] is None or palette[i][3] != 0xFF:
                break
            
            temp = CMPREncode._distance(palette[i], 0, colour, offset)
            
            if temp < dist:
                if temp == 0:
                    return i
                dist = temp
                best = i
        
        return best
    
    @staticmethod
    def _distance(colour1: bytes, offset1: int, colour2: bytes, offset2: int) -> int:
        """Calculate squared distance between two colors."""
        temp = 0
        for i in range(3):
            val = colour1[offset1 + i] - colour2[offset2 + i]
            temp += val * val
        return temp
    
    @staticmethod
    def round_width(width: int) -> int:
        """Round width up to multiple of 8."""
        return width + ((8 - (width % 8)) % 8)
    
    @staticmethod
    def round_height(height: int) -> int:
        """Round height up to multiple of 8."""
        return height + ((8 - (height % 8)) % 8)
