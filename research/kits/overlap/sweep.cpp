// Optional challenge: look for an unattainable loss above the first positive one.
// This uses bounded weight-set propagation, independent of the residue search.
#include <bit>
#include <cstdint>
#include <deque>
#include <iostream>
#include <stdexcept>
#include <vector>

int main() {
    unsigned cases = 0, largest = 0, first = 0;
    for (unsigned m = 5; m < 40000; m += 2) {
        const unsigned h = std::bit_width(m) - std::popcount(m);
        if (!h) continue;
        // h is attainable. Once every loss from a through a+h-1 is
        // attainable, adding h proves every loss >= a is attainable.
        const std::uint64_t mask = (std::uint64_t{1} << (2*h)) - 1;
        std::vector<std::uint64_t> reachable(m);
        std::deque<unsigned> queue{0};
        reachable[0] = 1;
        while (!queue.empty() && !(reachable[0] & 2)) {
            const auto carry = queue.front();
            queue.pop_front();
            for (unsigned digit : {0u, 1u}) {
                const auto sum = carry + digit*m;
                const auto output = sum & 1;
                const auto child = sum / 2;
                if (!(digit || output) && child % 2) continue;
                const auto loss = digit && !output;
                const auto added = (reachable[carry] << loss) & mask & ~reachable[child];
                if (added) {
                    reachable[child] |= added;
                    queue.push_back(child);
                }
            }
        }
        const auto positive = reachable[0] & ~std::uint64_t{1};
        if (!positive) throw std::logic_error("prefix witness missing");
        const auto a = static_cast<unsigned>(std::countr_zero(positive));
        if (a > h) throw std::logic_error("minimum exceeds known witness");
        if (a != 1 && positive != ((mask >> a) << a)) {
            std::cerr << "interior gap at multiplier " << m << '\n';
            return 1;
        }
        if (a > largest) {
            first = m;
            largest = a;
        }
        ++cases;
    }
    std::cout << cases << " multipliers, no interior gaps, largest minimum "
              << largest << " first at " << first << '\n';
    return cases == 19985 ? 0 : 1;
}
