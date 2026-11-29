#include <iostream>
#include <string>

#include "PsvPfsParserConfig.h"

int main(int argc, char** argv)
{
    if (argc < 4)
    {
        std::cout << "Usage: psvpfsparser_cli <src_dir> <dst_dir> <zRIF>" << std::endl;
        std::cout << "  src_dir: directory containing the app/patch files (e.g. PCSG01030)" << std::endl;
        std::cout << "  dst_dir: output directory for decrypted files" << std::endl;
        return -1;
    }

    std::string src = argv[1];
    std::string dst = argv[2];
    std::string zrif = argv[3];
    std::string arg;

    return execute(zrif, src, dst, F00DEncryptorTypes::native, arg, nullptr);
}
